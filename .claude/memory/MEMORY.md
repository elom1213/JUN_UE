# Memory Index — JUN_UE

한 줄 = 한 메모. 자세한 내용은 각 파일에 있으니 필요할 때 열어본다.

**저장소 규칙(플러그인 구조 · 검증 방법 · 함정)은 루트 `CLAUDE.md` 에 있다.**
모든 세션 공통 규칙(한국어 · 푸시 · 커밋)은 `JUN_Claude/CLAUDE.md` 가 전역으로 로드한다.

- [JUN_UE 분리 배경 · 푸시 대상 함정](jun-ue-plugin-repo.md) — 왜 마야 repo 에 안 섞었나, origin/main (Dnable_repo 아님)
- [UE 파이썬 헤드리스 검증](unreal-python-tool-verify.md) — `UnrealEditor-Cmd -run=pythonscript` + 실측 확인된 동작 (자동 마운트, EditorDialog, UE_ADDITIONAL_PLUGIN_PATHS, sys.path 충돌, **CallInEditor 버튼으로 모달 안에서 창 안 닫고 실행**)
- [A00530 JUN Renamer](wip-a00530-jun-renamer.md) — Asset Renamer 이식 + Trim/Copy Name. EUW 도킹 탭, v01.02 루트 VerticalBox `Root` + 파이썬 조립 UI 스파이크(v01.04 Default/Copy Name 모드 + 공용 AssetList = 마야 TSL 대응). EUW 는 5.4 저장. UI 영어만
- [WORKLOG 갱신 규칙](worklog-maintenance.md) — 일지 갱신 시 Maya_Python 월 롤링 규칙(현재 월만 루트, 지난 달 `Docs/worklog/`) + 요청 · 한 일 · 검증 포맷
- [A00510 Bone Viewport](wip-a00510-bone-viewport.md) — PersonaOptions CDO 로 본 draw mode. `BoneDrawSize` 는 리플렉션이 없어 C++ 아니면 불가. 팝업은 Apply/Reset 버튼으로 창 유지
- [A00540 Setup Tool](wip-a00540-setup-tool.md) — 프로파일 JSON 을 버튼 하나로 적용, 파일 단계는 에디터 종료 뒤 helper.py. 첫 프로파일 Claude MCP(5.8+). 테스트 = Project_JUN. 에디터 확인 대기
