"""
obsidian-mcp — MCP server for Obsidian vaults
Run: obsidian-mcp --vault /path/to/vault
"""

import argparse
import sys
from mcp.server.fastmcp import FastMCP
import core.vault as vault

mcp = FastMCP("obsidian")


# ──────────────────────────────────────────────
# Tools
# ──────────────────────────────────────────────

@mcp.tool()
def search_notes(query: str) -> str:
    """Search notes by content. Returns matching notes with excerpts."""
    results = vault.search_notes(query)
    if not results:
        return f"No notes found matching '{query}'."
    lines = [f"Found {len(results)} note(s) matching '{query}':\n"]
    for r in results:
        lines.append(f"### {r['title']}")
        lines.append(f"Path: {r['path']}")
        lines.append(f"Excerpt: ...{r['excerpt']}...")
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
def get_note(path: str) -> str:
    """Get the full content of a note by its path (e.g. 'folder/note.md')."""
    note = vault.get_note(path)
    parts = [f"# {note['title']}", f"Path: {note['path']}"]
    if note.get("tags"):
        parts.append(f"Tags: {', '.join(note['tags'])}")
    parts.append("")
    parts.append(note["content"])
    return "\n".join(parts)


@mcp.tool()
def create_note(title: str, content: str, folder: str = "") -> str:
    """
    Create a new note in the vault.
    - title: Note title (becomes filename)
    - content: Markdown content
    - folder: Optional subfolder path (e.g. 'Projects/Work')
    """
    result = vault.create_note(title, content, folder)
    return f"Created note: {result['path']}"


@mcp.tool()
def update_note(path: str, content: str) -> str:
    """Replace the entire content of a note."""
    result = vault.update_note(path, content)
    return f"Updated note: {result['path']}"


@mcp.tool()
def append_to_note(path: str, content: str) -> str:
    """Append content to the end of an existing note."""
    result = vault.append_to_note(path, content)
    return f"Appended to note: {result['path']}"


@mcp.tool()
def list_notes(folder: str = "") -> str:
    """
    List all notes in the vault or a specific folder.
    - folder: Optional subfolder to list (empty = entire vault)
    """
    notes = vault.list_notes(folder)
    if not notes:
        label = f"'{folder}'" if folder else "vault"
        return f"No notes found in {label}."
    label = f"'{folder}'" if folder else "vault"
    lines = [f"{len(notes)} note(s) in {label}:\n"]
    for n in notes:
        lines.append(f"- {n['title']}  ({n['path']})  — {n['modified']}")
    return "\n".join(lines)


@mcp.tool()
def get_daily_note(date: str = "") -> str:
    """
    Get or create a daily note.
    - date: YYYY-MM-DD format (default: today)
    """
    note = vault.get_daily_note(date)
    parts = [f"# Daily Note: {note['title']}", f"Path: {note['path']}", ""]
    parts.append(note["content"])
    return "\n".join(parts)


@mcp.tool()
def search_by_tag(tag: str) -> str:
    """Find all notes that contain a specific tag (e.g. 'work', 'todo')."""
    results = vault.search_by_tag(tag)
    if not results:
        return f"No notes found with tag '#{tag}'."
    lines = [f"Found {len(results)} note(s) with tag '#{tag}':\n"]
    for r in results:
        tags_str = ", ".join(r.get("tags", []))
        lines.append(f"- {r['title']}  ({r['path']})  tags: {tags_str}")
    return "\n".join(lines)


@mcp.tool()
def get_backlinks(note_title: str) -> str:
    """Find all notes that link to a given note using [[wiki-links]]."""
    results = vault.get_backlinks(note_title)
    if not results:
        return f"No notes link to '[[{note_title}]]'."
    lines = [f"Found {len(results)} note(s) linking to '[[{note_title}]]':\n"]
    for r in results:
        lines.append(f"- {r['title']}  ({r['path']})")
    return "\n".join(lines)


@mcp.tool()
def get_recent_notes(limit: int = 10) -> str:
    """Get the most recently modified notes."""
    notes = vault.get_recent_notes(limit)
    if not notes:
        return "No notes found."
    lines = [f"Recent {len(notes)} note(s):\n"]
    for n in notes:
        lines.append(f"- {n['title']}  ({n['path']})  — {n['modified']}")
    return "\n".join(lines)


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Obsidian MCP Server")
    parser.add_argument(
        "--vault",
        required=True,
        help="Path to your Obsidian vault folder",
    )
    args = parser.parse_args()
    vault.set_vault_path(args.vault)
    print(f"obsidian-mcp: serving vault at '{args.vault}'", file=sys.stderr)
    mcp.run()


if __name__ == "__main__":
    main()
