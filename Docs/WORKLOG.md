---
title: 작업 일지 (WORKLOG) — Unreal
aliases: [WORKLOG, 작업일지, devlog, UE 작업일지]
tags: [worklog, unreal, unreal-python]
updated: 2026-12-15
---

# 작업 일지 (WORKLOG) — Unreal

git 커밋 기록을 근거로 하루 작업을 요약한다. 최신 날짜가 위.
마야 쪽 일지는 `Maya_Python/JUN_All/docs/WORKLOG.md` 에 따로 있다.

**이 파일은 현재 월을 담는다.** 지난 달은 [`worklog/`](worklog/) 로 내려간다 —
파일 자체는 늘 이 경로에 있으므로 이 문서를 가리키는 링크는 깨지지 않는다.
트리거와 절차는 [`worklog/README.md`](worklog/README.md).

> [!info] 보기
> Obsidian 에서 `JUN_UE/Docs` 를 vault(또는 폴더)로 열면 속성/태그/링크가 동작한다.
> 굵게/링크가 별표째 보이면 소스 모드이므로 `Ctrl+E` 로 읽기/라이브 프리뷰 전환.

---

## 지난 달 보관

| 월 | 파일 | 작업일 |
|----|------|--------|
| 2026-11 | [`worklog/2026-11.md`](worklog/2026-11.md) | 1일 |
| 2026-09 | [`worklog/2026-09.md`](worklog/2026-09.md) | 1일 |
| 2026-08 | [`worklog/2026-08.md`](worklog/2026-08.md) | 2일 |

---

## 2026-12-15 (오늘)

> [!summary] **`A00550_recipe_toolset` v01.02 — 그래프 코멘트 툴 3개** (플러그인 v01.20→01.21) `#A00550` `#mcp` `#recipe`
- 요청: 레시피 `RIG_A000010` 갱신 — 애님 블루프린트에 트위스트 · RBF · 카와이 노드를 만들면 그 노드 **위에** 제목만 있는 코멘트(`Twist` · `RBF` · `KWI`)를 단다.
- 확인: 엔진 기본 MCP 툴셋 `BlueprintTools` 에는 코멘트 노드를 만드는 툴이 없다. 파이썬에는 `BlueprintGraphEditor.add_comment_node` 가 있다(엔진 소스 + 헤드리스 실측).
  코멘트는 `UK2Node` 가 아니라 `find_nodes` · `delete_node` 로 다룰 수 없고, 위치는 파이썬으로 읽을 수 없다.
- 한 일: `core.py` 에 `add_node_comment`(노드 위 · 폭 = 노드 폭 · 높이 40 · 간격 20, 같은 글자가 있으면 거부) · `comment_texts` · `remove_graph_comment`,
  `toolset.py` 에 MCP 툴 `add_node_comment` · `list_graph_comments` · `remove_graph_comment`. 툴이 늘어 **에디터 재시작 필요**.
- 문서: [A00550_RecipeToolset](Tools/A00550_RecipeToolset.md) 1 · 4 · 5장, `CHANGELOG.md` v01.21.
- 검증: `verify_a00550_recipe_toolset.py` 5.8.4 **73/73** (코멘트 17개 추가). 5.4 는 돌리지 않음.
- 실사용: MANU 에디터(재시작 뒤)에서 MCP 로 불러 SIN Set011 애님 블루프린트 3개의 메인 AnimGraph 에 코멘트 4개(`Twist` 3 · `RBF` 1)를 달고 컴파일 · 저장했다 (레시피 `RIG_A000010` 4.7).

> [!summary] **`A00550_recipe_toolset` v01.00 — JUN Recipe Toolset (MCP 툴셋, UE 5.8+)** (플러그인 v01.18→01.19) `#A00550` `#mcp` `#recipe`
- 요청: 레시피 `RIG_A000010`(JUN_Recipe)이 KawaiiPhysics 플러그인 없이 실행되게 의존을 없애고, "템플릿 복제 + 스켈레톤 교체" 툴을 만든다. 계획서 먼저.
- 결정: 번호 · 이름 `A00550_recipe_toolset` / `JunRecipeToolset` · 템플릿 에셋은 사용자가 5.4 에서 제작 · 메뉴 없음.
- 확인(헤드리스 5.8.4): 애님 블루프린트의 `target_skeleton` 은 `set_editor_property` 로 바뀐다(복제본 포함) ·
  레이어 그래프는 `remove_function_graph` 로 지워진다 · **프리뷰 메시는 파이썬으로 지정할 수 없다**(인자에서 뺌) ·
  애니메이션 레이어를 새로 만드는 함수는 없다 → 템플릿 복제.
- 한 일: `core.py`(unreal 만 의존) · `toolset.py`(등록, uclass 는 세션 모듈에 두어 세션당 1 회) · `init_unreal.py` 등록 블록.
  실패하면 복제본을 지우고, 기존 에셋은 덮어쓰지 않는다.
- 문서: [A00550_RecipeToolset](Tools/A00550_RecipeToolset.md), [계획서](Plans/A00550_RecipeToolset_Plan.md), `CHANGELOG.md` v01.19.
- 검증: `verify_a00550_recipe_toolset.py` 5.8.4 **50/50**, 5.4.4 **6/6**(툴셋 미등록 확인). 
- 정정 · 실사용: MANU 에디터에서 MCP 로 두 툴을 불러 SIN Set011 애님 블루프린트 3개를 만들었다(레시피 `RIG_A000010`).
  그때 **템플릿 레이어의 입력 포즈와 출력이 이어져 있지 않음**을 확인 — 문서 · 툴 설명의 "바로 이어져 있다" 를 바로잡았다.
- v01.01 (플러그인 v01.20): 사용자 피드백 — 만든 애님 블루프린트의 프리뷰 메시가 전부 스켈레톤 기본 메시(Top)로 보였다.
  `AnimBlueprintFactory.preview_skeletal_mesh` 로 **만들 때** 지정할 수 있음을 찾아 `create_anim_blueprint` 에 `preview_mesh` 추가.
  "프리뷰 메시는 파이썬으로 지정할 수 없다" 는 앞선 결론은 **이미 있는 에셋에 한해서만** 맞다. 템플릿 복제본은 여전히 불가. 검증 5.8.4 56/56.

## 2026-12-13

> [!summary] **`A00540_setup_tool` v01.00 — JUN Setup Tool + 프로파일 `Claude MCP` (UE 5.8+)** (플러그인 v01.17→01.18) `#A00540` `#setup` `#mcp`
- 요청: 원하는 언리얼 세팅 묶음을 Profile 로 분류해 버튼 하나로 적용하는 툴. 생성 · 수정은 Claude, 삭제는 사용자.
  첫 프로파일 `Claude MCP` — Unreal MCP · All Toolsets · Terminal 활성화, Auto Start Server, Terminal Startup Commands 3줄,
  `ModelContextProtocol.GenerateClientConfig ClaudeCode`. 기존 툴은 5.8 미만에서도 계속 동작해야 함. 계획서 먼저 → 결정 뒤 구현.
- 결정: 도킹 탭(사용자가 A00530 EUW 를 5.4 에서 복제 → `EUW_SetupTool`, 탭 제목 `JUN Setup Tool`) · 삭제 = 파일 삭제 ·
  재시작 뒤 자동 이어서 실행 · 프로파일은 툴 폴더 `profiles/`. 테스트 프로젝트 `H:\235_JUN_UE_Project\Project_JUN`(사용자 지정).
- 확인(P0, 5.8.4 소스 + 헤드리스): 플러그인 식별자 `ModelContextProtocol` · `AllToolsets` · `Terminal`, 설정 `bAutoStartServer`(소스 기본값 false) ·
  `StartupCommands`(TArray) — 둘 다 `config=EditorPerProjectUserSettings`. 파이썬 클래스가 없어 `save_config` 불가,
  `ConfigSettingsToolset` 은 Editor Preferences 창을 연 뒤에야 섹션이 등록됨 → 쓸 수 없음. ini 배열은 접두어 없는 줄 반복이어야 읽힘.
- 한 일: 파일 단계(`.uproject` · ini)는 **에디터가 꺼진 뒤** 도우미 프로세스(`helper.py`, 엔진 python.exe)가 고치고 에디터를 다시 띄움.
  콘솔 단계는 다음 시작 때 `pending.resume_on_startup()`. 모듈 `profiles` · `files` · `helper`(unreal 무의존) / `core` · `pending` · `ui`.
  `.uplugin` 에 5.8 전용 의존성을 넣지 않아 5.4 ~ 5.7 에서 툴은 열리고 `Claude MCP` 만 Apply 가 꺼짐.
- 문서: [A00540_SetupTool](Tools/A00540_SetupTool.md) (프로파일 작성 규칙 §3), [계획서](Plans/A00540_SetupTool_Plan.md), `CHANGELOG.md` v01.18.
- 검증: `verify_a00540_setup.py` 5.4.4 · 5.5.4 · 5.7.4 **31/31**, 5.8.4 **29/29** + 끝에서 끝(플러그인 꺼진 새 프로젝트 → Apply → 도우미 5/5 →
  다음 시작 `.mcp.json` · 6 단계 Done, **4/4 · 6/6**). 회귀 `verify_menu` 5/5 · `verify_a00530_renamer` 91/91 (5.4.4 · 5.8.4).
  `Project_JUN` 에디터 확인(탭 모양 · Restart Now · Terminal 의 `claude`)은 대기.

> [!summary] **`A00530_jun_renamer` v01.12 — 이름을 바꾸면 옛 이름 에셋이 함께 남던 문제 수정** (플러그인 v01.16→01.17) `#A00530` `#rename` `#bugfix`
- 요청: Windows 10 · UE 5.8.4 에서 Insert 로 이름을 바꾸면 `file_01` · `file_01_test` 가 둘 다 남는다. 증상이 있는지 확인하고 있으면 고칠 것.
- 확인: 사용자 프로젝트 로그(`Project_JUN_2.log`)에서 SK · SKEL · PHY 3종 rename 직후 툴이 옛 패키지를 `save_asset` 으로 다시 저장하다
  `Illegal reference to private object` 로 실패하고, 옛 `.uasset` 이 지워지지 않은 기록을 찾음.
  엔진 소스 `ObjectTools::CleanupAfterSuccessfulDelete` — 옛 패키지를 무언가가 아직 참조하면 옛 파일 삭제를 건너뛴다.
  스크래치 · 사용자 프로젝트(복제본)에서 그대로 따라 해서는 재현 안 됨 → 옛 패키지를 일부러 붙잡아 같은 상태를 만들어 **재현**
  (재시작 뒤 옛 · 새 6개). 옛 파일은 로더가 쥐고 있어 바로 못 지움(`WinError 32`), `ResetLoaders` 는 파이썬에 없음.
- 한 일: `core._settle_old_package()` — 옛 자리에 리디렉터가 메모리에 있을 때만 그 패키지를 저장(옛 파일을 다시 로드하던 `save_asset(옛 경로)` 제거).
  리디렉터 없이 옛 파일이 남으면 새 `leftovers.py` 가 즉시 → 세션 중 2초마다 재시도(최대 2분) → 다음 시작(`init_unreal.py`) 순으로 지운다.
  미룬 목록 `Saved/JUNTools/rename_leftovers.json`, 시작 때는 새 파일이 있고 옛 파일이 바뀌지 않았을 때만 삭제.
  `unreal.ObjectRedirector` 는 파이썬에 노출돼 있지 않아 클래스 이름으로 판정.
- 문서: [A00530_JUNRenamer](Tools/A00530_JUNRenamer.md) 5절 · 8절, `CHANGELOG.md` v01.17.
- 검증: UE 5.8.4 GUI 에디터 — 세션 중 해제 경로 · 다음 시작 정리 경로 모두 새 이름 3개만 남음. 일반 경우(UI 흐름 SK · SKEL · PHY, MI 참조 Material) 회귀 없음.
  사용자 프로젝트에 만든 시험용 `/Game/_JUNRenameTest` 는 지움, 원본 에셋 수정 시각 그대로.

## 2026-12-11

> [!summary] **`A00530_jun_renamer` v01.11 — Default 모드에 n 번째 자리 문자열 삽입 (Insert)** (플러그인 v01.15→01.16) `#A00530` `#rename`
- 요청: JUN_Renamer 의 Default 모드에서 n 번째 자리에 원하는 문자열을 삽입하는 기능. **이미 있으면 만들지 말 것.**
- 확인: `naming.py` · `ui.py` · `ui_tab.py` 를 훑어 기존 연산이 Trim · Search/Replace · Prefix · Suffix · 네이밍 규칙 · 텍스트 정리뿐임을 확인 → 위치 지정 삽입은 없어서 새로 만들었다.
- 한 일: 순수 로직 `naming.insert_at(name, text, index, from_end)` — `index` = 앞에 남길 글자 수(0 = 맨 앞), `from_end` 면 뒤에서 셈(0 = 맨 끝), 범위를 넘으면 끝에 붙임.
  `RenameOptions` 에 `insert_text` · `insert_index` · `insert_from_end`, 계산 순서 Trim → Search/Replace → **Insert** → Prefix → Suffix (Prefix 를 붙여도 자리가 밀리지 않게).
  `Insert Text` 가 있으면 수동 입력으로 쳐서 Naming Convention 은 쓰지 않는다. 설정 패널 Rename 섹션에 `Insert Text` · `Insert At` · `Insert From End` (UI 문자열 영어).
  설정 클래스 구성이 바뀌어 `CLASS_LAYOUT` 3 → 4 — **에디터 재시작 필요**.
- 문서: [A00530_JUNRenamer](Tools/A00530_JUNRenamer.md) 3.3절 신설(Copy Name 은 3.4 로), `CHANGELOG.md` v01.16.
- 검증: `verify_a00530_renamer.py` 에 Insert 3개(2번째 자리 · 뒤에서 0 · 범위 초과) 추가 → 새 스크래치 프로젝트에서 UE 5.4.4 · 5.7.4 **91/91**.
  5.4 의 `MTAccessDetector` ensure 1건은 변경 전부터 나던 엔진 쪽 경고. 패널 모양은 에디터 확인 대기.
- 커밋 · 푸시: `88ce301` → `origin/main` (푸시 요청 턴에). 작업 트리의 `.obsidian/` · `.ref/` 는 이 세션 것이 아니라 그대로 둠.

> [!summary] **WORKLOG 월 롤링 도입** — Maya_Python 규칙 적용 `#worklog`
- 요청: 워크로그 문서를 만들고 요청 사항 · 작업 사항을 정리. 생성 규칙은 `Maya_Python` 을 따를 것.
- 한 일: 마야 규칙(`JUN_All/docs/worklog/README.md`)대로 루트 `Docs/WORKLOG.md` 는 **현재 월**만 담고, 지난 달은 [`worklog/`](worklog/) 로 **순수 이동** — 2026-08 · 2026-09 · 2026-11.
  루트 경로는 그대로 둠. 보관본의 상대 링크 2건에 `../` 를 붙임. 오늘 항목을 마야 포맷(요청 · 한 일 · 검증 · 태그)으로 다시 씀.

> [!summary] `A00530_jun_renamer` **목록 칸 겹침 수정** (플러그인 v01.14→01.15, 툴 v01.10)
- 요청: Default 모드에서 `MaterialInstanceConstant` 같은 긴 타입 이름이 Current Name 칸과 겹침. 드래그로 칸 폭 조절 또는 더 나은 방법.
- UMG 에 `Splitter` 가 없음을 5.4 · 5.7 에서 확인(드래그 열은 C++ 필요) → **Type 열 자동 맞춤**(숨긴 글자 Overlay, `umg.fit_width`)
  + 이름 · 상태 칸 말줄임(`umg.text(clip=True)`) + 행 툴팁에 전체 이름.
- 검증 5.4.4 · 5.7.4 **88/88**. 화면 폭은 에디터 확인 대기. #A00530 #widgets
