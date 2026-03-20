[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-1.0%2B-blueviolet?logo=anthropic&logoColor=white)](https://modelcontextprotocol.io/)

# obsidian-mcp

**Claude가 로컬 Obsidian 볼트를 직접 읽고 씁니다 — API 키 불필요, 완전 로컬.**

MCP(Model Context Protocol)를 통해 Claude Desktop과 Obsidian 볼트를 직접 연결합니다. 노트 검색, 아이디어 기록, 데일리 노트 확인, 백링크 탐색까지 — 모두 자연어 대화로. 데이터는 내 컴퓨터 밖으로 나가지 않습니다.

---

## 기능

- 🔍 **전체 텍스트 검색** — 볼트 전체에서 키워드로 노트 탐색
- 📝 **노트 읽기, 생성, 수정, 내용 추가** 지원
- 🗂️ **폴더별 노트 목록** 조회
- 📅 **데일리 노트** 읽기 및 자동 생성
- 🏷️ **태그(#tag) 기반 검색**
- 🔗 **백링크 탐색** — 특정 노트를 링크하는 모든 노트 찾기
- 🕐 **최근 수정 노트** — 마지막으로 작업한 노트 빠르게 불러오기
- 🔒 **완전 로컬 동작** — 클라우드 동기화 없음, 계정 불필요, 텔레메트리 없음
- ⚡ **자동 설치 마법사** — 볼트 자동 탐지 + Claude Desktop 설정 자동 적용

---

## 설치 방법

### 방법 A — 자동 설치 (권장)

```bash
git clone https://github.com/wjddusrb03/obsidian-mcp
cd obsidian-mcp
pip install -r requirements.txt
python setup_wizard.py
```

설치 마법사가 자동으로 처리합니다:
1. `obsidian.json`에서 Obsidian 볼트 경로 자동 탐지
2. `claude_desktop_config.json` 자동 수정
3. 자동 탐지 실패 시 수동 입력 안내로 전환

완료 후 Claude Desktop을 재시작하면 바로 사용 가능합니다.

### 방법 B — 수동 설정

`claude_desktop_config.json`에 아래 내용을 추가하세요.

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "obsidian": {
      "command": "python",
      "args": ["/path/to/obsidian-mcp/server.py", "--vault", "/path/to/your/vault"]
    }
  }
}
```

경로를 실제 값으로 교체한 뒤 Claude Desktop을 재시작하면 도구가 자동으로 등록됩니다.

---

## 사용 예시

설정이 끝나면 Claude에게 자연스럽게 말하면 됩니다.

> **나:** 내 노트에서 "딥워크"나 집중력 전략 관련 내용 찾아줘.
>
> **Claude:** '딥워크' 관련 노트 4개를 찾았습니다. **집중 시스템**, **주간 리뷰 템플릿**, **독서노트 - 딥워크**, **아침 루틴**...

---

> **나:** 오늘 데일리 노트에 뭐 써놨어?
>
> **Claude:** 2026-03-21 데일리 노트입니다: *"오전: 인증 리팩토링 완료. 오후: 팀장 1:1..."*

---

> **나:** Work 폴더에 "회의록 - Q2 기획" 노트 만들고 오늘 액션 아이템 넣어줘.
>
> **Claude:** `Work/회의록 - Q2 기획.md` 노트를 생성했습니다 ✓

---

> **나:** #리뷰 태그 달린 노트 찾아서 오래된 순으로 정리해줘.
>
> **Claude:** #리뷰 태그 노트 6개를 찾았습니다. 가장 오래된 건 **아티클 백로그** (47일 전 수정)와 **독서 목록**...

---

> **나:** "제텔카스텐 인덱스" 노트를 링크하고 있는 노트가 뭐야?
>
> **Claude:** `[[제텔카스텐 인덱스]]`를 링크하는 노트 12개를 찾았습니다. **영구노트 MOC**, **프로젝트 허브**, **데일리 노트 2026-03-15**...

---

## 도구 목록

| 도구 | 설명 |
|------|------|
| `search_notes` | 키워드로 노트 전체 검색, 발췌문 반환 |
| `get_note` | 경로로 특정 노트 전체 내용 읽기 |
| `create_note` | 새 노트 생성 (폴더 지정, 마크다운 내용 포함) |
| `update_note` | 기존 노트 전체 내용 교체 |
| `append_to_note` | 기존 내용은 건드리지 않고 노트 끝에 내용 추가 |
| `list_notes` | 볼트 전체 또는 특정 폴더의 노트 목록 조회 |
| `get_daily_note` | 오늘 또는 특정 날짜(`YYYY-MM-DD`)의 데일리 노트 읽기/생성 |
| `search_by_tag` | 특정 `#태그`가 달린 노트 검색 |
| `get_backlinks` | `[[wiki-link]]`로 특정 노트를 참조하는 모든 노트 찾기 |
| `get_recent_notes` | 최근 수정된 노트 N개 조회 |

---

## 왜 obsidian-mcp인가?

| | obsidian-mcp | 클라우드 기반 노트 도구 |
|---|---|---|
| **프라이버시** | 모든 데이터가 내 기기에만 존재 | 서드파티 서버에 동기화됨 |
| **API 키 필요** | 없음 | 대부분 필요 |
| **오프라인 동작** | 가능 | 불가 |
| **Obsidian 플러그인 필요** | 없음 | 경우에 따라 필요 |
| **비용** | 무료 | 대부분 유료 구독 |

---

## 요구사항

- Python 3.10 이상
- MCP를 지원하는 Claude Desktop
- Obsidian 볼트 (크기 무관)

**의존성** (pip으로 자동 설치):
- [`mcp`](https://pypi.org/project/mcp/) >= 1.0.0
- [`pyyaml`](https://pypi.org/project/PyYAML/) >= 6.0.0

---

## 프로젝트 구조

```
obsidian-mcp/
├── server.py          # MCP 서버 — 도구 정의 및 진입점
├── core/              # 볼트 읽기/쓰기 로직
├── setup_wizard.py    # 대화형 설치 마법사
├── pyproject.toml     # 패키지 메타데이터
└── requirements.txt   # 의존성 목록
```

---

## 라이선스

[MIT](LICENSE) — 자유롭게 사용, 수정, 배포하세요.

---

<p align="center">마크다운으로 생각하는 사람들을 위해 만들었습니다.</p>
