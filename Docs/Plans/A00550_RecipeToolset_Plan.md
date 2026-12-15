# A00550 — Recipe Toolset · 작업 계획서

> `JUN_Recipe` 의 레시피(첫 대상 `RIG_A000010` 디네이블 리깅 셋업)가 Unreal MCP 로 실행될 때 쓰는 **MCP 툴셋**을
> JUN 플러그인에 넣는다. 화면(UI)은 없다 — 에디터가 뜨면 툴셋이 등록되고, Claude 가 MCP 로 부른다.
> 목적은 두 가지다: **KawaiiPhysics 플러그인 의존 제거**, **"템플릿 복제 + 스켈레톤 교체" 로 애니메이션 레이어 확보**.

- **작성일**: 2026-12-15
- **작성자**: Ji Hun Park (Junny)
- **대상 저장소**: `JUN_UE` (플러그인 `JUNTools`, 현재 v01.18) · 레시피 문서는 `JUN_Recipe`
- **툴 번호**: `A00550_recipe_toolset` (A00540 다음) — §8 결정 1
- **상태**: **구현 완료 (P1 ~ P6)** — 2026-12-15. 남은 것: 켜진 에디터에서 MCP 로 부르는 확인, 레시피 반영(P7, JUN_Recipe), 오더 실행(P8, 따로 지시)
- **툴 문서**: [../Tools/A00550_RecipeToolset.md](../Tools/A00550_RecipeToolset.md) — 아래 본문은 구현 전 계획이고, 달라진 점은 진행 기록에 있다
- **결정 (2026-12-15)**: 툴 번호 · 이름 = `A00550_recipe_toolset` / `JunRecipeToolset` · 템플릿은 **사용자가 UE 5.4 에서** 만든다 ·
  메뉴 항목 없음 · 오더 실행(P8)은 따로 지시받는다 · 프리뷰 메시 지정은 실측 결과 불가라 뺐다
- **선행 문서**: [00_UE_Tool_Plugin_Guide.md](../00_UE_Tool_Plugin_Guide.md) ·
  `JUN_Recipe` 의 `recipes/RIG_A000010__DnableRigSetup.md` 8장, `docs/RIG_A000010_Review.md` D 장
- **시험 장소**: 호스트 프로젝트의 `/Game/MANU/Character/SIN/Set011/Rig/V001/JP__Test` (사용자 지정, 2026-12-15)

---

## ★ 진행 기록 — 실측 결과와 계획에서 달라진 점

### 2026-12-15 — P1 · P2 (템플릿 없이 되는 부분)

헤드리스, KawaiiPhysics 가 없는 빈 프로젝트. 검증 스크립트 [../verify/verify_a00550_recipe_toolset.py](../verify/verify_a00550_recipe_toolset.py).

| 엔진 | 결과 |
|------|------|
| 5.8.4 | **13/13** — 시작 시 툴셋 등록, 해제 → 재등록, 툴 1 생성 · 중복 거부 · `None` 스켈레톤 거부, 컴파일 |
| 5.4.4 | 플러그인이 오류 없이 뜨고(`toolset_registry` 없음 → 등록 건너뜀) 툴 1 로직 6개 항목 통과. 그 뒤 검증 스크립트의 실측 부분이 5.4 에 없는 API 를 불러 멈췄다 — 스크립트를 5.8 미만에서는 실측을 건너뛰게 고쳤고, **고친 뒤 5.4 재실행은 아직 안 했다** |

| 실측 | 결과 | 반영 |
|------|------|------|
| M1 (부분) | 새로 만든 애님 블루프린트의 `target_skeleton` 이 `set_editor_property` 로 바뀌고 컴파일된다 | 레이어가 든 **복제본**에서도 되는지는 템플릿이 생긴 뒤 확인 |
| M3 (부분) | `BlueprintEditorLibrary` 에 `remove_function_graph` · `remove_graph` · `rename_graph` 가 있다 | 레이어 그래프에 먹는지는 템플릿이 생긴 뒤 확인 |
| M4 | **프리뷰 메시는 파이썬으로 지정할 수 없다** — `SetPreviewMesh` 는 UFUNCTION 이 아니고 `PreviewSkeletalMesh` 는 `Failed to find property` | 두 툴에서 `preview_mesh` 인자를 뺐다. 레시피 4.1 의 "프리뷰 메시 = 그 메시" 는 실행 수단이 없다고 적는다 (P7) |
| M5 (부분) | `/Engine/EngineMeshes/SkeletalCube_Skeleton` 이 5.4 · 5.8 양쪽에 있고 로드된다 | 템플릿의 스켈레톤으로 쓴다 |
| M6 | 해제 → 재등록이 된다 | 툴셋 클래스는 세션 모듈에 두어 세션당 한 번만 만든다 (uclass 재등록 함정) |

### 2026-12-15 — P3 ~ P6 (템플릿 + 툴 2)

사용자가 `ABP_JUN_LayerTemplate` 을 5.4 에서 만들어 저장했다. 진짜 템플릿으로 남은 실측을 했다 (헤드리스 5.8.4).

| 실측 | 결과 |
|------|------|
| M1 | 레이어가 든 **복제본**에서도 `target_skeleton` 교체 + 컴파일이 된다 |
| M2 | 스켈레톤을 바꿔도 레이어 `RBF` · `KWI` 와 입력 포즈 이름이 그대로 남는다 |
| M3 | `remove_function_graph(blueprint, 이름)` 으로 레이어가 지워지고, 하나 · 둘 다 지워도 컴파일된다 |

최종 검증: 5.8.4 **50/50**, 5.4.4 **6/6**. 계획과 달라진 것은 `preview_mesh` 인자를 뺀 것 하나다.

**순서 변경**: 원래 P0 는 호스트의 기존 애님 블루프린트를 임시 템플릿으로 쓰려 했다. 사용자가 템플릿을 직접 만들기로 해서,
남은 실측(M1 · M2 · M3 의 레이어 부분)은 **진짜 템플릿으로 헤드리스에서** 한다 — 호스트 프로젝트를 건드리지 않는다.

---

## 0. 요약

| 항목 | 결론 |
|------|------|
| 무엇을 만드는가 | JUN 플러그인이 등록하는 MCP 툴셋 `JunRecipeToolset` — 툴 2개 |
| 툴 1 | `create_anim_blueprint` — 스켈레톤을 지정해 빈 애님 블루프린트를 만든다. 지금 빌려 쓰는 KawaiiPhysics 툴을 대신한다 |
| 툴 2 | `create_anim_blueprint_from_template` — 빈 `RBF` · `KWI` 레이어가 든 템플릿을 복제하고, 대상 스켈레톤을 바꾸고, 필요 없는 레이어를 지운다 |
| 왜 템플릿인가 | 애니메이션 레이어를 **새로 만드는** 엔진 함수가 파이썬에 노출되어 있지 않다. 이미 레이어가 든 에셋을 복제하는 것이 C++ 없이 되는 유일한 길이다 |
| 의존 제거 | 레시피가 쓰는 KawaiiPhysics 툴 2개(생성 · 컴파일)를 JUN 툴 · 엔진 기본 툴로 바꾼다. KawaiiPhysics 가 없는 프로젝트에서 검증한다 |
| 5.8 미만 | 툴셋은 UE 5.8+ 전용(툴셋 레지스트리가 5.8 부터). 그 아래에서는 **등록만 건너뛰고** 기존 툴은 그대로 동작한다 |
| 가장 큰 불확실성 | 복제본의 대상 스켈레톤을 파이썬으로 바꿀 수 있는가 — **P0 에서 먼저 실측**하고, 안 되면 멈춰서 보고한다 (§7) |

---

## 1. 요구 사항 (사용자 지정, 2026-12-15)

1. 레시피 `RIG_A000010` 은 **KawaiiPhysics 플러그인 없이도 실행되어야 한다.** 레시피는 Kawaii Physics 노드를 만들지 않는다.
2. **"템플릿 복제 + 스켈레톤 교체" 툴**을 만든다.
3. JUN 플러그인을 쓸 수 있는 언리얼 프로젝트라면 오더가 진행되어야 한다.
4. 레시피의 경로 · 이름 규칙은 MANU 프로젝트의 것을 유지한다 (툴은 경로 · 이름을 인자로 받고, 규칙은 레시피가 정한다).
5. 작업 전에 이 계획서를 쓴다.

---

## 2. 확인된 사실 · 아직 모르는 것

### 2.1 확인된 것 (2026-12-15, `MANU_JUN.uproject` 에디터 + MCP, 엔진 5.8.4)

| 사실 | 근거 |
|------|------|
| MCP 툴셋은 파이썬으로 등록된다 | KawaiiPhysics 플러그인 — `unreal.ToolsetDefinition` 을 상속한 클래스 + `@toolset_registry.tool_call` + `toolset_registry.registration.Registration([...]).register()` 를 `init_unreal.py` 에서 호출 |
| `toolset_registry` 가 없으면 `ImportError` | 같은 플러그인이 `try: import toolset_registry` 로 가른다 (5.8 미만 · 플러그인 꺼짐) |
| 스켈레톤을 지정한 애님 블루프린트 생성은 엔진 기능만으로 된다 | `unreal.AnimBlueprintFactory` 에 `target_skeleton` · `parent_class` 를 넣고 `AssetTools.create_asset` — KawaiiPhysics 툴의 본문이 이것뿐이다 |
| 엔진 기본 `BlueprintTools.create` 로는 안 된다 | `BlueprintFactory` 를 써서 스켈레톤을 넣을 자리가 없다 (소스) |
| 레이어를 만드는 스크립트 함수는 없다 | `BlueprintEditorLibrary.add_function_graph` 는 일반 함수 그래프를 만든다 — `JP__Test` 에서 실제로 불러 확인. 엔진 헤더 검색에서도 레이어 추가 함수 없음 |
| 레이어가 **이미 있으면** 나머지는 기본 툴로 된다 | 레이어 노드 타입(`LinkedAnimLayers\|{이름}-LinkedAnimLayer`)이 조회되고, 노드 생성 · 속성 쓰기 · 핀 연결 · 컴파일 · Pose Driver 속성 복사가 `JP__Test` 시험에서 됐다 |
| 대상 스켈레톤 속성은 편집 가능으로 선언되어 있다 | `AnimBlueprint.h` — `UPROPERTY(AssetRegistrySearchable, EditAnywhere, AdvancedDisplay, Category=ClassOptions) TargetSkeleton` |
| 플러그인 에셋 규칙 | 툴 전용 에셋은 `Content/A00NNN_<name>/`, 마운트 경로 `/JUNTools/` |

### 2.2 P0 에서 실측할 것

| 번호 | 질문 | 안 되면 |
|------|------|---------|
| M1 | 복제한 애님 블루프린트에 `set_editor_property("target_skeleton", …)` 가 먹고, 그 뒤 컴파일 · 저장 · 다시 열기가 되는가 | **계획 중단, 보고** (§7 대안) |
| M2 | 스켈레톤을 바꾼 뒤 레이어 그래프와 입력 포즈 노드(`InPose_RBF` · `InPose_KWI`)가 그대로 남는가 | 위와 같음 |
| M3 | 필요 없는 레이어를 지울 수 있는가 (`BlueprintEditorLibrary.remove_function_graph` 또는 `remove_graph`) | 구성별 템플릿 4개(없음 / RBF / KWI / 둘 다)로 바꾼다 |
| M4 | 프리뷰 메시를 파이썬으로 지정할 수 있는가 (`set_preview_mesh`) | 프리뷰 메시 지정은 범위에서 빼고 레시피에 "지정되지 않는다" 고 적는다 |
| M5 | 템플릿의 스켈레톤으로 엔진 기본 에셋(`/Engine/EngineMeshes/SkeletalCube_Skeleton`)을 쓸 수 있는가 — 어느 프로젝트에나 있어 참조가 끊기지 않는다 | 템플릿을 스켈레톤 없이 저장할 수 있는지 보고, 그것도 안 되면 §8 결정 3 을 다시 묻는다 |
| M6 | 편집 중 `Reload JUN Tools` 로 툴셋을 다시 등록할 수 있는가 (해제 → 재등록) | 툴셋 코드를 고칠 때마다 에디터 재시작 |

P0 는 최종 템플릿 없이 한다 — 호스트의 레이어가 든 기존 애님 블루프린트를 `JP__Test` 로 복제해 임시 템플릿으로 쓴다. 원본은 읽기만 한다.

---

## 3. 설계

### 3.1 구조

```
JUN_UE/
├── Content/
│   ├── A00550_recipe_toolset/
│   │   └── ABP_JUN_LayerTemplate.uasset      빈 RBF · KWI 레이어가 든 템플릿 (§3.4)
│   └── Python/
│       ├── init_unreal.py                    툴셋 등록 호출 추가 (try/except, 5.8+ 만)
│       └── jun_tools/tools/A00550_recipe_toolset/
│           ├── __init__.py
│           ├── core.py                       로직 — 툴셋 없이도 임포트된다 (헤드리스 검증용)
│           └── toolset.py                    JunRecipeToolset + register() / unregister()
└── Docs/
    ├── Tools/A00550_RecipeToolset.md         툴 가이드
    └── verify/verify_a00550_recipe_toolset.py
```

- 메뉴 항목이 없으므로 `registry.py` 의 `TOOLS` 에는 올리지 않는다 (§8 결정 5)
- `toolset.py` 만 `toolset_registry` 를 임포트한다. `core.py` 는 `unreal` 만 쓴다 — 5.8 미만에서도 `core.py` 는 깨지지 않는다
- 최상위 패키지는 기존 `jun_tools` 를 그대로 쓴다 (`sys.path` 충돌 규칙)

### 3.2 툴 1 — `create_anim_blueprint`

```
create_anim_blueprint(folder_path: str, asset_name: str, skeleton: Skeleton,
                      preview_mesh: SkeletalMesh | None = None) -> AnimBlueprint
```

- `AnimBlueprintFactory`(target_skeleton, parent_class = `AnimInstance`) 로 에셋을 만든다
- 같은 이름의 에셋이 있으면 **만들지 않고 오류** — 덮어쓰지 않는다 (레시피 4.0)
- `preview_mesh` 는 M4 가 되면 지정한다
- 컴파일 · 저장은 하지 않는다 — 레시피가 노드를 다 이은 뒤 엔진 기본 툴(`compile_blueprint` · `save_assets`)로 한다

### 3.3 툴 2 — `create_anim_blueprint_from_template`

```
create_anim_blueprint_from_template(folder_path: str, asset_name: str, skeleton: Skeleton,
                                    layers: list[str],
                                    preview_mesh: SkeletalMesh | None = None,
                                    template: AnimBlueprint | None = None) -> AnimBlueprint
```

1. 대상 이름의 에셋이 이미 있으면 오류
2. `layers` 의 이름이 전부 템플릿에 있는지 확인 — 없는 이름이 있으면 **아무것도 만들지 않고** 오류 (템플릿에 있는 레이어 이름을 메시지에 적는다)
3. 템플릿을 대상 경로로 복제
4. 복제본의 대상 스켈레톤을 `skeleton` 으로 교체
5. `layers` 에 없는 레이어 그래프를 지운다 (M3)
6. 컴파일해서 오류가 있으면 복제본을 지우고 오류 — 반쯤 만들어진 에셋을 남기지 않는다
7. 복제본을 돌려준다 (저장은 레시피가 한다)

- `layers = []` 이면 툴 1 과 같은 결과여야 한다 — 레시피는 레이어가 필요 없는 메시에는 툴 1 을 쓴다
- `template` 을 생략하면 플러그인의 `ABP_JUN_LayerTemplate` 을 쓴다. 프로젝트마다 다른 템플릿을 쓸 수 있게 인자로 열어 둔다
- 툴은 **레이어 안에 노드를 넣지 않는다.** RBF 의 Pose Driver 복사와 메인 그래프 연결은 레시피가 엔진 기본 툴로 한다

### 3.4 템플릿 에셋 `ABP_JUN_LayerTemplate`

| 항목 | 값 |
|------|-----|
| 경로 | `/JUNTools/A00550_recipe_toolset/ABP_JUN_LayerTemplate` |
| 메인 AnimGraph | Output Pose 만 (노드 없음) |
| 레이어 `RBF` | 입력 포즈 `InPose_RBF` ─▶ 출력 포즈 (바로 연결) |
| 레이어 `KWI` | 입력 포즈 `InPose_KWI` ─▶ 출력 포즈 (바로 연결) |
| 대상 스켈레톤 | 엔진 기본 스켈레톤 (M5) |

- 레이어 안을 바로 이어 두는 것은 레시피의 가정(Q15)과 같다 — 잇지 않으면 레이어가 포즈를 통과시키지 않는다
- 템플릿은 에디터에서 **사용자가 한 번 손으로 만든다** (레이어 추가는 사람만 할 수 있다) — §8 결정 3
- 다른 레시피가 다른 레이어 이름을 쓰게 되면 템플릿에 레이어를 더하면 된다. 툴은 이름 목록만 받는다

### 3.5 툴셋 등록

- `init_unreal.py` 에 기존 방식대로 `try/except` 블록 하나를 더한다:
  `import toolset_registry` 가 실패하면 조용히 건너뛰고, 등록 중 예외는 로그로 남긴다 (에디터 부팅은 계속)
- `.uplugin` 에 5.8 전용 플러그인 의존성을 **넣지 않는다** — 넣으면 5.8 미만에서 플러그인 전체가 안 뜬다 (A00540 과 같은 규칙)
- 툴의 설명문(독스트링)은 영어로 쓴다 — MCP 로 Claude 에게 보이는 문자열이다. 주석은 한국어

---

## 4. KawaiiPhysics 의존 제거

| 레시피가 지금 쓰는 것 | 바꿀 것 | 비고 |
|----------------------|---------|------|
| `KawaiiPhysicsToolset.create_anim_blueprint` | `JunRecipeToolset.create_anim_blueprint` · `…_from_template` | 이 계획의 툴 |
| `KawaiiPhysicsToolset.compile_anim_blueprint` | `BlueprintTools.compile_blueprint` (엔진 기본) | 엔진 기본 툴은 오류 메시지를 돌려주지 않고 예외를 낸다 — 레시피 보고에는 그 예외 문구를 적는다 |
| `KawaiiPhysicsToolset.layout_anim_graph` (시험 때 한 번 부름) | `BlueprintTools.arrange_nodes` 또는 생략 | 노드 위치는 `create_node` 의 `pos` 로 정한다 |

- 레시피의 카와이 세팅은 **빈 레이어 `KWI` 를 만드는 것**이고 Kawaii Physics 노드는 사용자가 나중에 넣는다. 레이어는 엔진 기능이라 플러그인이 없어도 만들어진다
- 제거 확인: KawaiiPhysics 가 없는 스크래치 프로젝트에서 헤드리스 검증 (§6.1) + 레시피 문서에 `KawaiiPhysicsToolset` 이 남지 않았는지 검색

---

## 5. 작업 단계

| 단계 | 내용 | 결과물 | 저장소 |
|------|------|--------|--------|
| **P0** | §2.2 M1 ~ M6 실측. 최소 구현(`core.py` 초안 + 등록)으로 `JP__Test` 에서 확인 | 실측 표 (이 문서 맨 위에 추가) | JUN_UE |
| P1 | 툴셋 골격 — `toolset.py`, `init_unreal.py` 등록, 5.8 미만 건너뛰기 | MCP `list_toolsets` 에 `JunRecipeToolset` 이 보인다 | JUN_UE |
| P2 | 툴 1 `create_anim_blueprint` | | JUN_UE |
| P3 | **사용자**: 템플릿 에셋을 만들어 저장 (§3.4) | `ABP_JUN_LayerTemplate.uasset` | JUN_UE |
| P4 | 툴 2 `create_anim_blueprint_from_template` | | JUN_UE |
| P5 | 검증 — 헤드리스(§6.1) + `JP__Test` 에서 MCP 로 끝에서 끝(§6.2) | 검증 스크립트 · 결과 | JUN_UE |
| P6 | 문서 — `Docs/Tools/A00550_RecipeToolset.md`, `WORKLOG.md`, `CHANGELOG.md`, 버전 v01.19 | | JUN_UE |
| P7 | 레시피 반영 — `RIG_A000010` 8장을 새 툴로 다시 쓰고 KawaiiPhysics 표기 제거, 검토 문서 D 장 갱신 | | JUN_Recipe |
| P8 | SIN Set011 오더 실행 (대기 중인 오더) — **사용자가 진행하라고 할 때** | | 호스트 에셋 |

- **P0 가 실패하면 P1 이후로 가지 않는다.** 실측 결과와 §7 의 대안을 보고하고 사용자가 정한다
- 단계마다 로컬 커밋한다. 푸시는 요청이 있을 때만 한다
- 시험 에셋은 `JP__Test` 안에만 만들고, 끝나면 지울지 사용자에게 묻는다

---

## 6. 검증

### 6.1 헤드리스 (KawaiiPhysics 없는 스크래치 프로젝트, 엔진 5.8)

빈 `.uproject` + JUN 플러그인 + 툴셋 레지스트리 플러그인만 켠 상태에서 `-run=pythonscript` 로 확인한다.

1. 툴셋이 등록된다 / `toolset_registry` 가 없으면 예외 없이 건너뛴다
2. 툴 1: 엔진 기본 스켈레톤으로 애님 블루프린트가 만들어지고, 같은 이름으로 다시 부르면 오류가 난다
3. 툴 2: `layers` = `[]` · `["RBF"]` · `["KWI"]` · `["RBF","KWI"]` 네 가지에서 남은 레이어 목록 · 입력 포즈 이름 · 대상 스켈레톤 · 컴파일 성공
4. 툴 2: 템플릿에 없는 레이어 이름을 주면 에셋이 하나도 남지 않는다
5. 기존 툴(A00500 ~ A00540) 회귀 — 메뉴 등록이 그대로다
6. 5.8 미만 엔진(설치된 것이 있으면)에서 플러그인이 예외 없이 뜬다

### 6.2 에디터 + MCP (`MANU_JUN.uproject`, `JP__Test`)

1. MCP `list_toolsets` 에 툴셋이 보이고 두 툴의 입력 형식이 나온다
2. Set011 스켈레톤으로 툴 2(`["RBF"]`) → 레이어 노드 타입이 조회된다 → 레이어 안에 Pose Driver 6개를 복사해 잇는다 →
   메인 그래프 `Copy Pose ─▶ 트위스트 ─▶ RBF ─▶ Output` → 컴파일 → 저장 → 다시 읽어 대조
3. 위 과정에서 `KawaiiPhysicsToolset` 의 툴을 한 번도 부르지 않는다

---

## 7. 위험과 대응

| 위험 | 대응 |
|------|------|
| **M1 / M2 실패 — 스켈레톤 교체가 안 되거나 레이어가 깨진다** | 계획을 멈추고 보고한다. 대안: (가) JUN 플러그인에 C++ 에디터 모듈을 추가해 레이어 생성 함수를 만든다 — "빌드 없이 쓴다" 는 전제가 깨지므로 사용자 결정. (나) 레이어만 사용자가 손으로 추가하고 레시피가 이어서 채운다 |
| 스켈레톤 교체가 컴파일은 되지만 숨은 문제를 남긴다 (헤더 주석이 "참조하는 애니메이션을 함께 바꾸지 않으면 오류" 라고 경고) | 템플릿은 애니메이션을 하나도 참조하지 않는다. 그래도 저장 → 에디터 재시작 → 다시 열기까지 확인하고, 사용자가 에디터에서 직접 열어 본다 |
| 템플릿을 5.8 에서 저장하면 5.8 미만 프로젝트에서 열리지 않는다 | 그 에셋은 5.8+ 전용 툴만 쓴다. 다만 하위 버전에서 플러그인 콘텐츠를 훑을 때 경고가 나는지 §6.1-6 에서 확인한다 — §8 결정 2 |
| 다른 프로젝트에 엔진 기본 스켈레톤 에셋이 없다 | 엔진 콘텐츠라 모든 프로젝트에 있다. M5 에서 경로를 확인한다 |
| 툴셋 코드 수정이 에디터 재시작을 요구한다 | M6 — 해제 후 재등록이 되면 `Reload JUN Tools` 에 연결한다 |
| 호스트(팀 프로젝트)의 에셋을 건드린다 | 시험은 `JP__Test` 안에서만. 원본 에셋은 읽기만. 호스트 버전 관리에는 올리지 않는다 |
| 이 PC 가 자주 비정상 종료된다 (12월 이벤트 로그) | 단계마다 문서 갱신 + 로컬 커밋. 시험 에셋은 저장 전까지 메모리에만 있으므로 종료되면 다시 만든다 |

---

## 8. 결정이 필요한 것

| 번호 | 질문 | 추천 |
|------|------|------|
| 1 | 툴 번호와 이름 | `A00550_recipe_toolset`, 툴셋 이름 `JunRecipeToolset` |
| 2 | 템플릿 에셋을 저장할 엔진 버전 — 저장소 규칙은 "에셋은 5.4 에서 저장" 인데 이 에셋은 5.8+ 툴만 쓴다 | 5.4 에디터를 쓸 수 있으면 규칙대로 5.4 에서 만든다. 번거로우면 5.8 에서 만들고 규칙의 예외로 문서에 적는다 |
| 3 | 템플릿을 누가 만드는가 | **사용자가 에디터에서 손으로** (§3.4 표대로, 2 ~ 3분). 대안: P0 의 임시 템플릿(호스트 에셋 복제본)에서 노드를 지워 만들 수도 있지만, 팀 프로젝트 에셋에서 나온 파일이 개인 플러그인 저장소에 들어가므로 추천하지 않는다 |
| 4 | 프리뷰 메시 지정을 툴에 넣는가 | 넣는다 (M4 가 되면). 레시피 4.1 이 "프리뷰 메시 = 그 메시" 를 요구한다 |
| 5 | 메뉴(`Tools > JUN`)에 항목을 두는가 | 두지 않는다. MCP 전용이다 |
| 6 | P8(SIN Set011 오더 실행)을 이 작업에 이어서 바로 하는가 | P7 까지 끝낸 뒤 보고하고, 실행은 따로 지시받는다 |

---

## 9. 범위 밖

- 레이어를 **새로 만드는** 기능 (C++ 가 필요하다 — §7 대안 가)
- 레시피의 경로 · 이름 규칙을 프로젝트별로 바꾸는 장치 (MANU 프로젝트 것을 유지 — 요구 4)
- 컨트롤릭 · 피직스 에셋 생성 툴 — 엔진 기본 툴셋에 있다. 이번 오더에는 필요 없고, 불러 본 적이 없어 다음 오더에서 확인한다
- Kawaii Physics 노드의 생성 · 설정
- 호스트 버전 관리(SVN)에 에셋을 올리는 일
