# A00550 — JUN Recipe Toolset

레시피(`JUN_Recipe`)가 MCP 로 부르는 에셋 생성 툴. 엔진 기능만 써서 **프로젝트 플러그인 없이** 동작한다.

- **버전**: v01.02 (2026-12-15) — 그래프 코멘트 툴 3개 추가 · v01.01 `create_anim_blueprint` 에 `preview_mesh` 추가 · v01.00 첫 버전(툴 2개)
- **엔진**: UE **5.8 이상** (툴셋 레지스트리가 5.8 부터). 그 아래에서는 등록만 건너뛰고 나머지 JUN 툴은 그대로 뜬다
- **필요 플러그인**: `ToolsetRegistry` (MCP 를 쓰는 프로젝트라면 켜져 있다). KawaiiPhysics 등 프로젝트 플러그인은 필요 없다
- **메뉴**: 없음 — MCP 툴셋 `JunRecipeToolset` 으로만 쓴다
- **모듈**: `jun_tools/tools/A00550_recipe_toolset/` (`core.py` 로직 · `toolset.py` 등록)
- **에셋**: `Content/A00550_recipe_toolset/ABP_JUN_LayerTemplate.uasset` (`/JUNTools/A00550_recipe_toolset/ABP_JUN_LayerTemplate`)
- **계획서**: [../Plans/A00550_RecipeToolset_Plan.md](../Plans/A00550_RecipeToolset_Plan.md)

---

## 1. 툴

MCP 에서 보이는 툴셋 이름은 `jun_tools.tools.A00550_recipe_toolset.toolset.JunRecipeToolset` 이다.

| 툴 | 인자 | 하는 일 |
|----|------|---------|
| `create_anim_blueprint` | `folder_path` · `asset_name` · `skeleton` · `preview_mesh`(생략 가능) | 스켈레톤을 지정한 빈 애님 블루프린트. `preview_mesh` 를 주면 프리뷰 메시로 지정한다. 컴파일 · 저장하지 않는다 |
| `create_anim_blueprint_from_template` | `folder_path` · `asset_name` · `skeleton` · `layers` · `template`(생략 가능) | 레이어 템플릿을 복제 → 스켈레톤 교체 → `layers` 에 없는 레이어 삭제 → 컴파일. 저장하지 않는다 |
| `add_node_comment` | `node` · `text` | 노드 **바로 위**에 **제목만 있는** 코멘트 노드를 만든다. 컴파일 · 저장하지 않는다 |
| `list_graph_comments` | `graph` | 그래프에 있는 코멘트의 글자 목록 |
| `remove_graph_comment` | `graph` · `text` | 글자가 `text` 인 코멘트를 전부 지우고 개수를 돌려준다. 없으면 오류 |

- `layers` 는 남길 레이어 이름 목록이다 (`["RBF"]`, `["RBF", "KWI"]`). 레이어가 필요 없으면 `[]` — 생략할 수 없다
  (UE 5.8 의 MCP 가 생략 가능한 리스트 인자를 변환하지 못한다).
- 같은 경로에 에셋이 있으면 **만들지 않고 오류**를 낸다. 덮어쓰지 않는다.
- 템플릿에 없는 레이어를 요구하면 복제하기 전에 오류를 낸다. 복제한 뒤 실패하면 복제본을 지운다.
- 저장은 호출하는 쪽이 한다 (엔진 기본 `AssetTools` 등).
- **프리뷰 메시는 `create_anim_blueprint` 로 만들 때만 지정된다.** 이미 있는 애님 블루프린트에는 지정할 방법이 없어서(4장),
  `create_anim_blueprint_from_template` 로 만든 것은 스켈레톤의 기본 프리뷰 메시로 보인다. 손으로는 애님 블루프린트 에디터의 Preview Scene Settings 에서 바꾼다.
- **코멘트 툴** — 엔진 기본 `BlueprintTools` 에는 코멘트 노드를 만드는 툴이 없다(`create_node` 의 노드 타입에 코멘트가 없다).
  - `add_node_comment` 의 코멘트는 폭 = 노드 폭, 높이 = 40(제목 줄만 보이는 값, `core.COMMENT_HEIGHT`), 노드 위로 20(`core.COMMENT_GAP`) 띄운 자리에 놓인다.
    노드를 감싸지 않고, 코멘트 안에 든 노드도 없다. 메인 AnimGraph · 레이어 그래프 · 일반 블루프린트 그래프 어디서나 된다.
  - 같은 글자의 코멘트가 그 그래프에 이미 있으면 **만들지 않고 오류**를 낸다. 빈 글자도 거부한다.
  - 코멘트는 `UK2Node` 가 아니라서 `BlueprintTools.find_nodes` · `delete_node` 로는 보이지도 지워지지도 않는다 → `list_graph_comments` · `remove_graph_comment`.
  - 노드를 옮긴 뒤 코멘트를 다시 맞추려면 지우고 다시 만든다 (코멘트 위치를 읽거나 옮기는 스크립트 함수가 없다, 4장).

## 2. 템플릿 `ABP_JUN_LayerTemplate`

| 항목 | 내용 |
|------|------|
| 대상 스켈레톤 | `/Engine/EngineMeshes/SkeletalCube_Skeleton` (5.4 · 5.8 양쪽에 있다) |
| 메인 AnimGraph | Output Pose 만 |
| 레이어 `RBF` | 입력 포즈 `InPose_RBF` 와 Output Pose — **서로 이어져 있지 않다** |
| 레이어 `KWI` | 입력 포즈 `InPose_KWI` 와 Output Pose — **서로 이어져 있지 않다** |

레이어 안의 연결은 호출하는 쪽이 `BlueprintTools.connect_pins` 로 한다 (노드를 끼우든, 바로 잇든).
2026-12-15 의 첫 문서는 "바로 이어져 있다" 고 적었는데 틀렸다 — 검증이 노드 종류만 보고 연결은 보지 않았다. MCP 로 읽어 보고 바로잡았다.

- 사용자가 UE 5.4 에디터에서 만들어 저장했다 (플러그인이 지원하는 가장 낮은 엔진에서 저장해야 위 버전에서 열린다).
- **레이어를 더하려면** 5.4 에서 이 에셋에 레이어를 추가하고 저장한다. 코드는 템플릿에 있는 레이어를 그대로 읽으므로 고칠 것이 없다.
  검증 스크립트의 기대값(`["RBF", "KWI"]`)만 맞춘다.
- 다른 템플릿을 쓰려면 `template` 인자에 애님 블루프린트를 넘긴다.

## 3. 리로드

툴셋 클래스(`@unreal.uclass()`)는 같은 이름으로 다시 만들면 ensure 가 떠서, 세션 모듈에 두고 **세션당 한 번만** 만든다.
툴 본문은 호출 때마다 `core` 모듈을 다시 찾으므로 `core.py` 수정은 `Reload JUN Tools` 로 반영된다.
**툴을 추가하거나 이름 · 인자 · 설명을 바꿨을 때는 에디터를 재시작**해야 한다.

## 4. 실측 (UE 5.8.4, 2026-12-15)

| 항목 | 결과 |
|------|------|
| 애니메이션 레이어 새로 만들기 | **불가** — 노출된 함수가 없다. `BlueprintEditorLibrary.add_function_graph` 는 일반 함수 그래프를 만든다 |
| 대상 스켈레톤 교체 | `set_editor_property("target_skeleton", …)` 로 되고 컴파일된다 (복제본 포함) |
| 레이어 삭제 | `BlueprintEditorLibrary.remove_function_graph(blueprint, 이름)` |
| 프리뷰 메시 지정 — 만들 때 | 된다 — `AnimBlueprintFactory.preview_skeletal_mesh`. 컴파일 · 저장 뒤에도 남는다 (에셋 레지스트리 태그 `PreviewSkeletalMesh` 로 확인) |
| 프리뷰 메시 지정 — 이미 있는 에셋 | **불가** — `SetPreviewMesh` 는 UFUNCTION 이 아니고, `PreviewSkeletalMesh` 는 `set_editor_property` · `ToolsetLibrary.set_object_properties` 둘 다 거부하며, `duplicatetransient` 라 복제로도 넘어오지 않는다 |
| 코멘트 노드 만들기 | 된다 — `BlueprintGraphEditor.add_comment_node(text, location, size)`. AnimGraph · 레이어 그래프 포함, 컴파일 · 저장 뒤에도 남는다 |
| 코멘트 읽기 | 글자 `get_comment_text()` · 크기 `BlueprintEditorLibrary.get_node_size()` · 목록 `list_comment_nodes()`. **위치는 읽을 수 없다** — `get_node_pos` 는 `UK2Node` 전용이고 `node_pos_x` 는 `get_editor_property` 가 거부한다 |
| 툴셋 해제 → 재등록 | 된다 |

## 5. 검증

[../verify/verify_a00550_recipe_toolset.py](../verify/verify_a00550_recipe_toolset.py) — 스크래치 프로젝트에서 헤드리스로 돌린다
(`.uproject` 에 `ToolsetRegistry` 를 켠다. KawaiiPhysics 는 넣지 않는다).

| 엔진 | 결과 |
|------|------|
| 5.8.4 | **73/73** — 등록 · 툴 1(프리뷰 메시 포함) · 템플릿 내용 · 툴 2(두 레이어 / `RBF` / `KWI` / 없음) · 저장 · 거부와 되돌림 · 코멘트(생성 · 크기 · 중복 거부 · 목록 · 삭제 · 저장 · 레이어 안) |
| 5.4.4 | **6/6** — 플러그인 로드, 툴셋 미등록, 툴 1 로직 (v01.01 때 결과. v01.02 는 5.4 에서 돌리지 않았다) |

**켜진 에디터 + MCP (2026-12-15)**: MANU 프로젝트에서 두 툴을 MCP 로 불러 애님 블루프린트 3개를 만들었다
(JUN_Recipe `RIG_A000010`, SIN Set011). 레이어 안에 노드를 만들고 잇는 것, 메인 그래프의 레이어 노드, 컴파일, 저장까지 됐다.
