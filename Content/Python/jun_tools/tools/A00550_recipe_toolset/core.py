# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-15
#
# A00550 Recipe Toolset - 레시피(JUN_Recipe)가 MCP 로 부르는 툴의 로직 (unreal 만 의존).
#
# 이 모듈은 toolset_registry 를 임포트하지 않는다. 그래서 UE 5.8 미만에서도 임포트되고,
# 헤드리스 검증 스크립트가 MCP 없이 직접 부를 수 있다. MCP 노출은 toolset.py 가 맡는다.
#
# ── 실측 (UE 5.8.4, 2026-12-15) ─────────────────────────────────────────────
#   - 스켈레톤을 지정한 애님 블루프린트는 AnimBlueprintFactory(target_skeleton, parent_class) 로 만든다.
#     엔진 기본 BlueprintTools.create 는 BlueprintFactory 를 써서 스켈레톤을 넣을 수 없다.
#   - 프리뷰 메시는 **만들 때만** 지정할 수 있다 - AnimBlueprintFactory.preview_skeletal_mesh (팩토리가 SetPreviewMesh 를 부른다).
#     이미 있는 애님 블루프린트에는 지정할 길이 없다: UAnimBlueprint::SetPreviewMesh 는 UFUNCTION 이 아니고,
#     프로퍼티 PreviewSkeletalMesh 는 편집 지정자가 없어 set_editor_property · ToolsetLibrary.set_object_properties 둘 다 거부하며,
#     duplicatetransient 라 복제로도 넘어오지 않는다. 그래서 create_anim_blueprint 만 preview_mesh 를 받고,
#     템플릿 복제(create_anim_blueprint_from_template)는 받지 못한다 → 에디터는 스켈레톤의 기본 메시로 미리 본다.
#     지정됐는지는 에셋 레지스트리 태그 PreviewSkeletalMesh 로 읽는다 → preview_mesh_path().
#   - 만들어진 애님 블루프린트의 target_skeleton 은 set_editor_property 로 바뀌고 컴파일도 된다.
#   - 애니메이션 레이어를 **새로 만드는** 함수는 파이썬에 없다 (add_function_graph 는 일반 함수 그래프를 만든다).
#     그래서 빈 레이어가 든 템플릿을 복제한다 → create_anim_blueprint_from_template().
#     복제본에서도 스켈레톤 교체가 되고, 레이어 그래프는 remove_function_graph(blueprint, 이름) 으로 지워지며,
#     두 레이어 · 한 레이어 · 레이어 없음 모두 컴파일된다 (헤드리스, 진짜 템플릿으로 확인).
#   - 코멘트 노드는 BlueprintGraphEditor.add_comment_node(text, location, size) 로 만들어진다 (AnimGraph 포함).
#     엔진 기본 MCP 툴셋(BlueprintTools)에는 이 함수가 노출돼 있지 않아서 add_node_comment() 로 감싼다.
#     코멘트는 UK2Node 가 아니라서 list_all_nodes · get_node_pos 로는 보이지 않는다 → list_comment_nodes · get_comment_text.

import unreal

# 빈 애니메이션 레이어가 든 템플릿 (사용자 제작, UE 5.4 저장). 대상 스켈레톤은 엔진 기본 SkeletalCube_Skeleton.
TEMPLATE_PATH = "/JUNTools/A00550_recipe_toolset/ABP_JUN_LayerTemplate"
# 레이어가 아닌 그래프 - 지우는 대상에서 뺀다
BASE_GRAPHS = ("AnimGraph", "EventGraph")
# 노드 위에 놓는 제목만 있는 코멘트 - 높이는 제목 줄(글꼴 18)만 보이는 값, 간격은 코멘트 아래와 노드 위 사이
COMMENT_HEIGHT = 40
COMMENT_GAP = 20


def asset_path(folder_path, asset_name):
    """폴더 + 이름 → 에셋 경로 (`/Game/Folder/Name`)."""
    return "{}/{}".format(folder_path.rstrip("/"), asset_name)


def preview_mesh_path(anim_blueprint):
    """애님 블루프린트에 지정된 프리뷰 메시의 경로. 지정되지 않았으면 빈 문자열."""
    value = unreal.AssetRegistryHelpers.create_asset_data(anim_blueprint).get_tag_value("PreviewSkeletalMesh")
    return "" if value is None or str(value) == "None" else str(value)


def create_anim_blueprint(folder_path, asset_name, skeleton, preview_mesh=None):
    """대상 스켈레톤을 지정해 빈 애님 블루프린트를 만든다. 컴파일 · 저장은 하지 않는다.

    preview_mesh 를 주면 그 메시를 프리뷰 메시로 지정한다. 메시의 스켈레톤이 skeleton 과 다르면 만들지 않는다.

    같은 경로에 에셋이 이미 있으면 만들지 않고 예외를 낸다 (덮어쓰지 않는다).
    """
    if skeleton is None:
        raise ValueError("skeleton must not be None.")
    path = asset_path(folder_path, asset_name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError("Asset already exists, nothing was created: {}".format(path))
    if preview_mesh is not None and preview_mesh.get_editor_property("skeleton") != skeleton:
        raise ValueError("preview_mesh {} does not use the skeleton {}. Nothing was created.".format(
            preview_mesh.get_name(), skeleton.get_name()))

    factory = unreal.AnimBlueprintFactory()
    factory.set_editor_property("target_skeleton", skeleton)
    factory.set_editor_property("parent_class", unreal.AnimInstance.static_class())
    if preview_mesh is not None:
        factory.set_editor_property("preview_skeletal_mesh", preview_mesh)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, folder_path.rstrip("/"), unreal.AnimBlueprint, factory)
    if not isinstance(asset, unreal.AnimBlueprint):
        raise RuntimeError("Unable to create an Anim Blueprint at {}".format(path))

    return asset


def _graph_names(blueprint):
    return [graph.get_name() for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint)]


def layer_names(blueprint):
    """애님 블루프린트의 애니메이션 레이어 이름 (AnimGraph 를 뺀 애니메이션 그래프)."""
    names = []
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() in BASE_GRAPHS:
            continue
        if graph.get_class().get_name() == "AnimationGraph":
            names.append(graph.get_name())
    return names


def create_anim_blueprint_from_template(folder_path, asset_name, skeleton, layers, template=None):
    """레이어 템플릿을 복제해, 대상 스켈레톤을 바꾸고 `layers` 에 없는 레이어를 지운 뒤 컴파일한다.

    저장은 하지 않는다. 같은 경로에 에셋이 있으면 만들지 않고, 템플릿에 없는 레이어를 요구하면
    복제하기 전에 예외를 낸다. 복제한 뒤에 실패하면 복제본을 지우고 예외를 다시 낸다.
    """
    if skeleton is None:
        raise ValueError("skeleton must not be None.")
    path = asset_path(folder_path, asset_name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError("Asset already exists, nothing was created: {}".format(path))

    if template is None:
        template = unreal.load_asset(TEMPLATE_PATH)
        if template is None:
            raise RuntimeError("Layer template not found: {}".format(TEMPLATE_PATH))
    if not isinstance(template, unreal.AnimBlueprint):
        raise ValueError("template must be an Anim Blueprint.")

    wanted = list(layers)
    available = layer_names(template)
    missing = [name for name in wanted if name not in available]
    if missing:
        raise ValueError("Template {} has no layer {} (it has {}). Nothing was created.".format(
            template.get_name(), missing, available))

    blueprint = unreal.EditorAssetLibrary.duplicate_asset(template.get_outermost().get_name(), path)
    if not isinstance(blueprint, unreal.AnimBlueprint):
        raise RuntimeError("Unable to duplicate the layer template to {}".format(path))
    try:
        blueprint.set_editor_property("target_skeleton", skeleton)
        library = unreal.BlueprintEditorLibrary
        for name in layer_names(blueprint):
            if name in wanted:
                continue
            library.remove_function_graph(blueprint, name)
            if name in _graph_names(blueprint):
                raise RuntimeError("Unable to remove layer {}".format(name))
        library.compile_blueprint(blueprint)
        status = blueprint.get_editor_property("status")
        if status not in (unreal.BlueprintStatus.BS_UP_TO_DATE,
                          unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS):
            raise RuntimeError("Compile failed after the skeleton change (status {})".format(status))
    except Exception:
        unreal.EditorAssetLibrary.delete_asset(path)
        raise
    return blueprint


def _graph_editor(graph):
    editor = unreal.BlueprintGraphEditor.get_graph_editor(graph)
    if editor is None:
        raise RuntimeError("Unable to open a graph editor for {}".format(graph))
    return editor


def comment_texts(graph):
    """그래프에 있는 코멘트 노드의 글자 목록."""
    return [str(comment.get_comment_text()) for comment in _graph_editor(graph).list_comment_nodes()]


def add_node_comment(node, text):
    """노드 바로 위에 제목만 있는 코멘트 노드를 만든다. 코멘트 안에 든 노드는 없다 (노드를 감싸지 않는다).

    폭은 노드의 폭, 높이는 제목 줄만 보이는 COMMENT_HEIGHT 이고, 노드 위로 COMMENT_GAP 만큼 띄운다.
    같은 글자의 코멘트가 그 그래프에 이미 있으면 만들지 않고 예외를 낸다. 컴파일 · 저장은 하지 않는다.
    """
    if node is None:
        raise ValueError("node must not be None.")
    text = (text or "").strip()
    if not text:
        raise ValueError("text must not be empty. Nothing was created.")
    graph = node.get_outer()
    if not isinstance(graph, unreal.EdGraph):
        raise ValueError("{} is not a graph node.".format(node))
    if text in comment_texts(graph):
        raise RuntimeError("Comment already exists in {}, nothing was created: {}".format(graph.get_name(), text))

    position = node.get_node_pos()
    width = int(unreal.BlueprintEditorLibrary.get_node_size(node).x)
    location = unreal.Vector2D(position.x, position.y - COMMENT_GAP - COMMENT_HEIGHT)
    comment = _graph_editor(graph).add_comment_node(text, location, unreal.Vector2D(width, COMMENT_HEIGHT))
    if comment is None:
        raise RuntimeError("Unable to create the comment {} in {}".format(text, graph.get_name()))
    return comment


def remove_graph_comment(graph, text):
    """그래프에서 글자가 `text` 인 코멘트 노드를 전부 지우고 지운 개수를 돌려준다. 없으면 예외를 낸다."""
    editor = _graph_editor(graph)
    targets = [comment for comment in editor.list_comment_nodes() if str(comment.get_comment_text()) == text]
    if not targets:
        raise RuntimeError("No comment {} in {}. Nothing was removed.".format(text, graph.get_name()))
    for comment in targets:
        editor.remove_comment_node(comment)
    return len(targets)
