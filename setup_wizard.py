"""
obsidian-mcp 설치 마법사
실행: python setup_wizard.py  또는  obsidian-mcp setup

흐름:
1. Obsidian 볼트 경로 자동 탐지 (obsidian.json)
2. Claude Desktop config 자동 탐지
3. 자동 연동 시도
4. 실패 시 수동 입력으로 fallback
"""

import json
import os
import sys
import shutil
from pathlib import Path


# ──────────────────────────────────────────────
# 경로 상수
# ──────────────────────────────────────────────

def _obsidian_config_path() -> Path:
    """OS별 Obsidian 앱 설정 파일 위치"""
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / "obsidian" / "obsidian.json"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "obsidian" / "obsidian.json"
    else:
        return Path.home() / ".config" / "obsidian" / "obsidian.json"


def _claude_config_path() -> Path:
    """OS별 Claude Desktop 설정 파일 위치"""
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    else:
        return Path.home() / ".config" / "claude" / "claude_desktop_config.json"


def _server_path() -> str:
    """이 프로젝트의 server.py 절대 경로"""
    return str(Path(__file__).parent / "server.py")


# ──────────────────────────────────────────────
# Step 1: Obsidian 볼트 자동 탐지
# ──────────────────────────────────────────────

def detect_vaults() -> list[dict]:
    """
    Obsidian obsidian.json 에서 볼트 목록 읽기
    반환: [{"name": "...", "path": "..."}]
    """
    config = _obsidian_config_path()
    if not config.exists():
        return []
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
        vaults = data.get("vaults", {})
        result = []
        for vault_id, info in vaults.items():
            path = info.get("path", "")
            name = info.get("name") or Path(path).name
            if path and Path(path).exists():
                result.append({"name": name, "path": path})
        return result
    except Exception:
        return []


# ──────────────────────────────────────────────
# Step 2: Claude Desktop config 탐지 및 수정
# ──────────────────────────────────────────────

def detect_claude_config() -> Path | None:
    """Claude Desktop config 파일 존재 여부 확인"""
    path = _claude_config_path()
    return path if path.exists() else None


def write_mcp_config(vault_path: str) -> Path:
    """
    Claude Desktop config.json 에 obsidian-mcp 항목 추가/덮어쓰기
    기존 설정은 보존하고 mcpServers 항목만 수정
    """
    config_path = _claude_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)

    # 기존 config 읽기 (없으면 빈 dict)
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            config = {}
    else:
        config = {}

    # 기존 파일 백업
    if config_path.exists():
        backup = config_path.with_suffix(".json.bak")
        shutil.copy2(config_path, backup)

    # mcpServers 항목 추가
    config.setdefault("mcpServers", {})
    config["mcpServers"]["obsidian"] = {
        "command": sys.executable,
        "args": [_server_path(), "--vault", vault_path],
    }

    config_path.write_text(
        json.dumps(config, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return config_path


# ──────────────────────────────────────────────
# UI 헬퍼
# ──────────────────────────────────────────────

def _print_header():
    print()
    print("=" * 52)
    print("  obsidian-mcp 설치 마법사")
    print("=" * 52)
    print()


def _success(msg: str):
    print(f"  [OK] {msg}")


def _warn(msg: str):
    print(f"  [!!] {msg}")


def _info(msg: str):
    print(f"  --> {msg}")


# ──────────────────────────────────────────────
# 메인 흐름
# ──────────────────────────────────────────────

def run():
    _print_header()

    # ── 1단계: 볼트 자동 탐지 ──────────────────
    print("[1/3] Obsidian 볼트 탐지 중...")
    vaults = detect_vaults()
    vault_path = None

    if vaults:
        _success(f"{len(vaults)}개의 볼트를 찾았습니다.")
        print()

        if len(vaults) == 1:
            v = vaults[0]
            print(f"  볼트: {v['name']}")
            print(f"  경로: {v['path']}")
            print()
            answer = input("  이 볼트를 사용할까요? [Y/n] ").strip().lower()
            if answer in ("", "y", "yes"):
                vault_path = v["path"]
        else:
            print("  발견된 볼트 목록:")
            for i, v in enumerate(vaults, 1):
                print(f"  {i}. {v['name']}  ({v['path']})")
            print()
            while True:
                choice = input(f"  사용할 볼트 번호를 입력하세요 [1-{len(vaults)}]: ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(vaults):
                    vault_path = vaults[int(choice) - 1]["path"]
                    break
                print("  올바른 번호를 입력해주세요.")
    else:
        _warn("Obsidian 볼트를 자동으로 찾을 수 없습니다.")

    # ── 수동 입력 fallback ─────────────────────
    if not vault_path:
        print()
        print("[수동 입력] 볼트 폴더 경로를 직접 입력해주세요.")
        _info("예시 (Windows): C:\\Users\\이름\\Documents\\MyVault")
        _info("예시 (Mac):     /Users/이름/Documents/MyVault")
        print()
        while True:
            raw = input("  볼트 경로: ").strip().strip('"').strip("'")
            if Path(raw).is_dir():
                vault_path = raw
                break
            _warn(f"경로를 찾을 수 없습니다: {raw}")
            _info("폴더가 실제로 존재하는지 확인해주세요.")

    _success(f"볼트 경로 확정: {vault_path}")
    print()

    # ── 2단계: Claude Desktop 탐지 ────────────
    print("[2/3] Claude Desktop 설정 파일 탐지 중...")
    claude_config = detect_claude_config()

    if claude_config:
        _success(f"설정 파일 발견: {claude_config}")
    else:
        _warn("Claude Desktop 설정 파일을 찾을 수 없습니다.")
        _info(f"새로 생성합니다: {_claude_config_path()}")
    print()

    # ── 3단계: config.json 수정 ────────────────
    print("[3/3] Claude Desktop에 obsidian-mcp 등록 중...")
    try:
        written = write_mcp_config(vault_path)
        _success(f"설정 완료: {written}")
        if claude_config:
            _info("기존 설정은 .json.bak 파일로 백업했습니다.")
    except Exception as e:
        print()
        _warn(f"자동 등록 실패: {e}")
        print()
        _manual_config_guide(vault_path)
        return

    # ── 완료 ──────────────────────────────────
    print()
    print("=" * 52)
    print("  설치 완료!")
    print("=" * 52)
    print()
    print("  다음 단계:")
    print("  1. Claude Desktop을 완전히 종료")
    print("  2. Claude Desktop 재시작")
    print("  3. 대화창에서 아래처럼 사용:")
    print()
    print('     "내 노트에서 프로젝트 관련 내용 찾아줘"')
    print('     "오늘 회의 내용 노트로 저장해줘"')
    print('     "최근에 수정한 노트 10개 보여줘"')
    print()


def _manual_config_guide(vault_path: str):
    """자동 등록 실패 시 수동 가이드 출력"""
    config_path = _claude_config_path()
    server = _server_path()
    python = sys.executable

    print("  [수동 등록 방법]")
    print(f"  아래 파일을 열어주세요: {config_path}")
    print()
    print("  'mcpServers' 항목에 다음을 추가하세요:")
    print()
    snippet = {
        "mcpServers": {
            "obsidian": {
                "command": python,
                "args": [server, "--vault", vault_path],
            }
        }
    }
    print(json.dumps(snippet, indent=2, ensure_ascii=False))
    print()


if __name__ == "__main__":
    run()
