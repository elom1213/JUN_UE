---
name: worklog-maintenance
description: "WORKLOG 를 갱신할 때는 Maya_Python 의 월 롤링 규칙을 따른다 (Docs/WORKLOG.md = 현재 월, 지난 달은 Docs/worklog/YYYY-MM.md)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0eecdf1f-b564-412d-979b-51201e29b233
  modified: 2026-12-11T02:58:10.684Z
---

JUN_UE 의 작업 일지를 갱신할 때는(사용자가 "워크로그/일지 갱신" 을 요청하거나, 툴을 추가·수정해
CLAUDE.md 4장에 따라 `Docs/WORKLOG.md` 를 함께 고칠 때) **Maya_Python 워크로그 규칙**을 따른다.
규칙 원문은 `Docs/worklog/README.md` (마야 원본: `Maya_Python/JUN_All/docs/worklog/README.md`).

**Why:** 2026-12-11 사용자가 "워크로그 생성 규칙은 Maya_Python 의 규칙을 따라" 라고 지정했고,
"앞으로 워크로그 규칙에 따라 갱신해야 할 때면 갱신하라" 고 기억해 두라고 했다.
그 전에는 JUN_UE 일지가 롤링 없이 한 파일에 쌓이고 항목도 짧은 3줄 요약이었다.

**How to apply:**
- **월이 바뀌었으면 먼저 롤링** — 루트 `Docs/WORKLOG.md` 에 지난 달 `## YYYY-MM-DD` 블록이 있으면
  `Docs/worklog/YYYY-MM.md` 로 **본문 그대로** 옮기고(상대 링크만 `../`), 루트 `## 지난 달 보관` 표와
  `worklog/README.md` 보관 목록에 한 줄씩. 루트 파일 경로는 절대 옮기지 않는다. 헤딩 수 보존 확인.
- 항목 포맷: `## YYYY-MM-DD (오늘)` 아래 `> [!summary] **제목** (버전) \`#태그\`` + `- 요청:` / `- 원인:`(있으면) /
  `- 한 일:` / `- 검증:` (+ 커밋 · 푸시). 최신이 위, 같은 날짜는 섹션 하나. frontmatter `updated:` 갱신.
- 한국어 요약 · 식별자 영어 · 표준 마크다운 링크(`[[wikilink]]` 금지).
- 커밋 스코프 `docs(worklog)`. 푸시는 그 턴 요청이 있을 때만(전역 규칙 2장).
