from __future__ import annotations

import re
import datetime
from pathlib import Path

import yaml

# ---------------------------------------------------------------------------
# Internal state
# ---------------------------------------------------------------------------

_vault_path: Path | None = None


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def set_vault_path(path: str) -> None:
    global _vault_path
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"Vault path does not exist: {p}")
    if not p.is_dir():
        raise NotADirectoryError(f"Vault path is not a directory: {p}")
    _vault_path = p


def _safe_path(rel: str) -> Path:
    """Resolve a relative path inside the vault, blocking path traversal."""
    resolved = (_vault() / rel).resolve()
    if not str(resolved).startswith(str(_vault().resolve())):
        raise PermissionError(f"Access denied: path escapes vault: {rel}")
    return resolved


def get_vault_path() -> str:
    if _vault_path is None:
        raise RuntimeError("Vault path has not been set. Call set_vault_path() first.")
    return str(_vault_path)


def _vault() -> Path:
    if _vault_path is None:
        raise RuntimeError("Vault path has not been set. Call set_vault_path() first.")
    return _vault_path


# ---------------------------------------------------------------------------
# Frontmatter helpers
# ---------------------------------------------------------------------------

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
_INLINE_TAG_RE = re.compile(r"(?<!\S)#([A-Za-z0-9_\-/]+)")


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Return (frontmatter_dict, body_without_frontmatter)."""
    match = _FRONTMATTER_RE.match(raw)
    if not match:
        return {}, raw
    try:
        fm = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        fm = {}
    body = raw[match.end():]
    return fm, body


def _extract_tags(frontmatter: dict, body: str) -> list[str]:
    tags: list[str] = []

    # Tags from frontmatter 'tags' key (string, list, or comma-separated)
    fm_tags = frontmatter.get("tags", [])
    if isinstance(fm_tags, str):
        fm_tags = [t.strip() for t in fm_tags.split(",") if t.strip()]
    if isinstance(fm_tags, list):
        tags.extend(str(t) for t in fm_tags)

    # Inline #tags in body
    inline = _INLINE_TAG_RE.findall(body)
    tags.extend(inline)

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for t in tags:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique


def _title_from_path(md_path: Path) -> str:
    return md_path.stem


def _safe_read(md_path: Path) -> str | None:
    try:
        return md_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


# ---------------------------------------------------------------------------
# Note operations
# ---------------------------------------------------------------------------

def list_notes(folder: str = "") -> list[dict]:
    root = _vault()
    base = (root / folder) if folder else root

    if not base.exists():
        return []

    notes: list[dict] = []
    for md_path in sorted(base.rglob("*.md")):
        try:
            modified = md_path.stat().st_mtime
        except OSError:
            modified = 0.0
        rel = md_path.relative_to(root)
        notes.append({
            "path": str(rel).replace("\\", "/"),
            "title": _title_from_path(md_path),
            "modified": datetime.datetime.fromtimestamp(modified).strftime("%Y-%m-%d %H:%M"),
        })

    return notes


def get_note(path: str) -> dict:
    md_path = _safe_path(path)
    if not md_path.exists():
        raise FileNotFoundError(f"Note not found: {path}")

    raw = _safe_read(md_path)
    if raw is None:
        raise OSError(f"Could not read note: {path}")

    frontmatter, body = _parse_frontmatter(raw)
    tags = _extract_tags(frontmatter, body)
    rel = md_path.relative_to(_vault())

    return {
        "path": str(rel).replace("\\", "/"),
        "title": _title_from_path(md_path),
        "content": raw,
        "tags": tags,
        "frontmatter": frontmatter,
    }


def create_note(title: str, content: str, folder: str = "") -> dict:
    root = _vault()
    target_dir = (root / folder) if folder else root
    target_dir.mkdir(parents=True, exist_ok=True)

    # Sanitize title for use as filename
    safe_title = re.sub(r'[<>:"/\\|?*]', "_", title)
    md_path = target_dir / f"{safe_title}.md"

    if md_path.exists():
        raise FileExistsError(f"Note already exists: {md_path.relative_to(root)}")

    md_path.write_text(content, encoding="utf-8")
    rel = md_path.relative_to(root)

    return {
        "path": str(rel).replace("\\", "/"),
        "title": title,
    }


def update_note(path: str, content: str) -> dict:
    md_path = _safe_path(path)
    if not md_path.exists():
        raise FileNotFoundError(f"Note not found: {path}")

    md_path.write_text(content, encoding="utf-8")
    rel = md_path.relative_to(_vault())

    return {
        "path": str(rel).replace("\\", "/"),
        "title": _title_from_path(md_path),
    }


def append_to_note(path: str, content: str) -> dict:
    md_path = _safe_path(path)
    if not md_path.exists():
        raise FileNotFoundError(f"Note not found: {path}")

    with md_path.open("a", encoding="utf-8") as f:
        f.write(content)

    rel = md_path.relative_to(_vault())
    return {
        "path": str(rel).replace("\\", "/"),
        "title": _title_from_path(md_path),
    }


def delete_note(path: str) -> bool:
    md_path = _vault() / path
    if not md_path.exists():
        return False
    try:
        md_path.unlink()
        return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

def search_notes(query: str) -> list[dict]:
    if not query:
        return []

    root = _vault()
    query_lower = query.lower()
    results: list[dict] = []

    for md_path in root.rglob("*.md"):
        raw = _safe_read(md_path)
        if raw is None:
            continue

        lower_raw = raw.lower()
        idx = lower_raw.find(query_lower)
        if idx == -1:
            continue

        # Build a ~200-char excerpt centred on the match
        start = max(0, idx - 90)
        end = min(len(raw), idx + len(query) + 110)
        excerpt = raw[start:end].strip()
        if start > 0:
            excerpt = "…" + excerpt
        if end < len(raw):
            excerpt = excerpt + "…"

        # Simple score: count occurrences
        score = lower_raw.count(query_lower)

        rel = md_path.relative_to(root)
        results.append({
            "path": str(rel).replace("\\", "/"),
            "title": _title_from_path(md_path),
            "excerpt": excerpt,
            "score": score,
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def search_by_tag(tag: str) -> list[dict]:
    if not tag:
        return []

    # Normalise: strip leading '#' if provided
    clean_tag = tag.lstrip("#")
    root = _vault()
    results: list[dict] = []

    for md_path in root.rglob("*.md"):
        raw = _safe_read(md_path)
        if raw is None:
            continue

        frontmatter, body = _parse_frontmatter(raw)
        tags = _extract_tags(frontmatter, body)

        # Case-insensitive tag match
        if any(t.lower() == clean_tag.lower() for t in tags):
            rel = md_path.relative_to(root)
            results.append({
                "path": str(rel).replace("\\", "/"),
                "title": _title_from_path(md_path),
            })

    return results


def get_backlinks(note_title: str) -> list[dict]:
    if not note_title:
        return []

    # Obsidian wiki-link pattern: [[note_title]] or [[note_title|alias]]
    pattern = re.compile(
        r"\[\[" + re.escape(note_title) + r"(\|[^\]]+)?\]\]",
        re.IGNORECASE,
    )

    root = _vault()
    results: list[dict] = []

    for md_path in root.rglob("*.md"):
        # Skip the note itself
        if md_path.stem.lower() == note_title.lower():
            continue

        raw = _safe_read(md_path)
        if raw is None:
            continue

        if pattern.search(raw):
            rel = md_path.relative_to(root)
            results.append({
                "path": str(rel).replace("\\", "/"),
                "title": _title_from_path(md_path),
            })

    return results


# ---------------------------------------------------------------------------
# Daily notes
# ---------------------------------------------------------------------------

_DAILY_NOTES_FOLDER = "Daily Notes"


def get_daily_note(date: str = "") -> dict:
    if date:
        # Validate the supplied date string
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            raise ValueError(f"Invalid date format '{date}'. Expected YYYY-MM-DD.")
        date_str = date
    else:
        date_str = datetime.date.today().isoformat()

    rel_path = f"{_DAILY_NOTES_FOLDER}/{date_str}.md"
    md_path = _vault() / rel_path

    if md_path.exists():
        return get_note(rel_path)

    # Create the daily note with a minimal heading
    initial_content = f"# {date_str}\n\n"
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(initial_content, encoding="utf-8")

    return {
        "path": rel_path.replace("\\", "/"),
        "title": date_str,
        "content": initial_content,
        "tags": [],
        "frontmatter": {},
    }


# ---------------------------------------------------------------------------
# Recent notes
# ---------------------------------------------------------------------------

def get_recent_notes(limit: int = 10) -> list[dict]:
    root = _vault()
    notes: list[tuple[float, Path]] = []

    for md_path in root.rglob("*.md"):
        try:
            mtime = md_path.stat().st_mtime
        except OSError:
            continue
        notes.append((mtime, md_path))

    notes.sort(key=lambda x: x[0], reverse=True)

    results: list[dict] = []
    for mtime, md_path in notes[:limit]:
        rel = md_path.relative_to(root)
        results.append({
            "path": str(rel).replace("\\", "/"),
            "title": _title_from_path(md_path),
            "modified": datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M"),
        })

    return results
