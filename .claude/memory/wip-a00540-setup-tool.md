---
name: wip-a00540-setup-tool
description: A00540 JUN Setup Tool — 프로파일(JSON) 세팅 묶음을 버튼 하나로 적용. 파일 단계는 에디터 종료 뒤 helper.py, 첫 프로파일 Claude MCP(5.8+). P7 에디터 확인 대기
metadata:
  type: project
---

A00540 Setup Tool v01.00 (플러그인 v01.18, 2026-12-13). 프로파일 = `tools/A00540_setup_tool/profiles/<id>.json`.
**생성 · 수정은 Claude 가 JSON 으로, 삭제는 사용자가 탭의 Delete Profile** (사용자 요청). 작성 규칙 = `Docs/Tools/A00540_SetupTool.md` §3.

**Why:** 사용자가 UE 5.8 Claude MCP 세팅(플러그인 3개 · Auto Start Server · Terminal Startup Commands · GenerateClientConfig)을
손으로 하던 걸 버튼 하나로 원했고, 앞으로 다른 세팅도 프로파일로 늘릴 계획. 기존 툴은 5.8 미만에서도 동작해야 한다.

**How to apply:**
- 새 프로파일 요청이 오면 코드보다 JSON 을 먼저 생각한다. 5.8 전용이면 `min_engine` 필수, `.uplugin` 에 의존성 추가 금지.
- 설정 값은 파이썬으로 저장 불가 → ini 단계로 (에디터 종료 뒤 helper 가 씀). 배열은 `Key=` 줄 반복.
- 테스트 프로젝트: `H:\235_JUN_UE_Project\Project_JUN` (5.8, `Plugins/JUN` → 이 저장소 심볼릭 링크, 사용자 지정).
  헤드리스 실측은 스크래치에서, Project_JUN 은 에디터 확인용.
- 남은 일: Project_JUN 에서 Restart Now · 탭 모양 · Terminal 의 `claude` · MCP 연결 확인 (계획서 §6.2).
- 관련: [[unreal-python-tool-verify]] [[wip-a00530-jun-renamer]]
