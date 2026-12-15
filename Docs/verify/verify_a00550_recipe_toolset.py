# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-15
#
# A00550 Recipe Toolset - headless verification.
#
# Run against a SCRATCH project (it creates assets under /Game/JP__Verify and saves some of them -
# delete <Scratch>/Content/JP__Verify before running again).
# The scratch .uproject must enable the ToolsetRegistry plugin on UE 5.8+.
#
#   UnrealEditor-Cmd.exe <Scratch>.uproject -PLUGIN="<JUN_UE>/JUNTools.uplugin" ^
#       -run=pythonscript -script="<this file>" -unattended -nosplash -nullrhi -AbsLog="<log>"
#
# Then grep the log for "[A00550-VERIFY]".

import traceback

import unreal

TAG = "[A00550-VERIFY]"
RESULTS = []
FOLDER = "/Game/JP__Verify"
SKELETON_A = "/Engine/EngineMeshes/SkeletalCube_Skeleton"
SKELETON_B = "/Engine/EditorMeshes/SkeletalMesh/DefaultSkeletalMesh_Skeleton"
MESH_A = "/Engine/EngineMeshes/SkeletalCube"


def say(text):
    unreal.log("{} {}".format(TAG, text))


def check(name, condition, detail=""):
    RESULTS.append(bool(condition))
    say("{} {} {}".format("PASS" if condition else "FAIL", name, detail))


def measure(name, value):
    """판정이 아니라 실측값 기록 (계획서 2.2 의 M 항목)."""
    say("MEASURE {} = {}".format(name, value))


def raises(function):
    try:
        function()
    except Exception as error:
        return str(error)
    return None


def main():
    version = unreal.SystemLibrary.get_engine_version()
    say("engine {}".format(version))

    from jun_tools.tools.A00550_recipe_toolset import core

    # ── 등록 ────────────────────────────────────────────────────────────────
    try:
        import toolset_registry  # noqa: F401
        has_registry = True
    except ImportError:
        has_registry = False
    measure("toolset_registry importable", has_registry)
    toolset_class = None
    if has_registry:
        from toolset_registry._registry_interface import get_toolset_registry
        from jun_tools.tools.A00550_recipe_toolset import toolset
        toolset_class = toolset.toolset_class()
        registry = get_toolset_registry()
        check("registry available", registry.is_available())
        check("toolset registered at startup", registry.is_toolset_class_registered(toolset_class))
        check("toolset class built once", toolset.toolset_class() is toolset_class)
        # 리로드 뒤에도 해제 → 재등록이 되는가 (M6)
        toolset.unregister()
        check("unregister", not registry.is_toolset_class_registered(toolset_class))
        check("register again", toolset.register() and registry.is_toolset_class_registered(toolset_class))

    # ── 툴 1: create_anim_blueprint ─────────────────────────────────────────
    skeleton_a = unreal.load_asset(SKELETON_A)
    skeleton_b = unreal.load_asset(SKELETON_B)
    mesh_a = unreal.load_asset(MESH_A)
    check("engine skeletons load", skeleton_a is not None and skeleton_b is not None and mesh_a is not None,
          "{} / {} / {}".format(skeleton_a, skeleton_b, mesh_a))

    blueprint = core.create_anim_blueprint(FOLDER, "ABP_Verify_Core", skeleton_a)
    check("core creates AnimBlueprint", isinstance(blueprint, unreal.AnimBlueprint))
    check("target skeleton", blueprint.get_editor_property("target_skeleton") == skeleton_a)
    if hasattr(unreal.BlueprintEditorLibrary, "list_graphs"):   # 5.8+ 에만 있다
        graphs = sorted(graph.get_name() for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint))
        check("graphs", "AnimGraph" in graphs, str(graphs))
    error = raises(lambda: core.create_anim_blueprint(FOLDER, "ABP_Verify_Core", skeleton_a))
    check("existing asset is not overwritten", error is not None and "already exists" in error, str(error))
    check("None skeleton rejected", raises(lambda: core.create_anim_blueprint(FOLDER, "ABP_Verify_None", None)) is not None)
    check("nothing created for None skeleton", not unreal.EditorAssetLibrary.does_asset_exist(FOLDER + "/ABP_Verify_None"))
    if not has_registry:
        # 5.8 미만: 툴셋은 등록되지 않고, 아래 실측은 5.8+ API 를 쓴다. 플러그인이 뜨고 core 가 도는 것까지만 본다
        say("SUMMARY {}/{} passed (no toolset registry - measurements skipped)".format(sum(RESULTS), len(RESULTS)))
        return
    check("no preview mesh unless asked", core.preview_mesh_path(blueprint) == "", core.preview_mesh_path(blueprint))
    with_preview = core.create_anim_blueprint(FOLDER, "ABP_Verify_Preview", skeleton_a, mesh_a)
    check("core sets preview mesh", core.preview_mesh_path(with_preview) == mesh_a.get_path_name(), core.preview_mesh_path(with_preview))
    error = raises(lambda: core.create_anim_blueprint(FOLDER, "ABP_Verify_WrongMesh", skeleton_b, mesh_a))
    check("preview mesh of another skeleton rejected", error is not None and "does not use" in error, str(error))
    check("nothing created for wrong preview mesh", not unreal.EditorAssetLibrary.does_asset_exist(FOLDER + "/ABP_Verify_WrongMesh"))
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    measure("status after compile", blueprint.get_editor_property("status"))

    if toolset_class is not None:
        via_tool = toolset_class.create_anim_blueprint(FOLDER, "ABP_Verify_Tool", skeleton_a, mesh_a)
        check("tool creates AnimBlueprint", isinstance(via_tool, unreal.AnimBlueprint))
        check("tool sets preview mesh", core.preview_mesh_path(via_tool) == mesh_a.get_path_name(), core.preview_mesh_path(via_tool))
        unreal.BlueprintEditorLibrary.compile_blueprint(via_tool)
        check("preview mesh survives compile + save", unreal.EditorAssetLibrary.save_asset(FOLDER + "/ABP_Verify_Tool", False)
              and str(unreal.EditorAssetLibrary.find_asset_data(FOLDER + "/ABP_Verify_Tool").get_tag_value("PreviewSkeletalMesh")) == mesh_a.get_path_name())

    # ── 실측 ────────────────────────────────────────────────────────────────
    # M4 이미 있는 애님 블루프린트에는 프리뷰 메시를 지정할 수 없다 (만들 때 팩토리로만 된다). 엔진이 바뀌면 여기서 드러난다
    measure("M4 preview mesh settable", raises(
        lambda: blueprint.set_editor_property("preview_skeletal_mesh", mesh_a)) is None)
    # M1 (부분) 만들어진 애님 블루프린트의 대상 스켈레톤 교체 - 레이어가 든 복제본은 템플릿이 생긴 뒤 확인
    swap = core.create_anim_blueprint(FOLDER, "ABP_Verify_Swap", skeleton_a)
    error = raises(lambda: swap.set_editor_property("target_skeleton", skeleton_b))
    measure("M1 set target_skeleton error", error)
    measure("M1 target after set", swap.get_editor_property("target_skeleton"))
    unreal.BlueprintEditorLibrary.compile_blueprint(swap)
    measure("M1 status after compile", swap.get_editor_property("status"))
    # M3 레이어 그래프를 지울 때 쓸 함수가 있는가
    library = unreal.BlueprintEditorLibrary
    measure("M3 graph functions", [name for name in dir(library) if "graph" in name])

    # ── 툴 2: create_anim_blueprint_from_template ───────────────────────────
    def nodes_of(target, graph_name):
        graph = [g for g in library.list_graphs(target) if g.get_name() == graph_name][0]
        return unreal.BlueprintGraphEditor.get_graph_editor(graph).list_all_nodes()

    def layer_is_passthrough(target, layer):
        """레이어 안에 입력 포즈 InPose_<레이어> 와 Output Pose 만 있는가. (둘의 연결 여부는 보지 않는다 -
        템플릿은 둘을 잇지 않은 채로 저장돼 있다. 이름은 처음 쓴 그대로 둔다.)"""
        nodes = nodes_of(target, layer)
        kinds = sorted(node.get_class().get_name() for node in nodes)
        names = [str(node.get_editor_property("node").get_editor_property("name")) for node in nodes
                 if node.get_class().get_name() == "AnimGraphNode_LinkedInputPose"]
        return kinds == ["AnimGraphNode_LinkedInputPose", "AnimGraphNode_Root"] and names == ["InPose_" + layer], \
            "{} {}".format(kinds, names)

    template = unreal.load_asset(core.TEMPLATE_PATH)
    check("template loads", isinstance(template, unreal.AnimBlueprint))
    check("template layers", core.layer_names(template) == ["RBF", "KWI"], str(core.layer_names(template)))
    check("template skeleton is engine default", template.get_editor_property("target_skeleton") == skeleton_a)
    for layer in ("RBF", "KWI"):
        ok, detail = layer_is_passthrough(template, layer)
        check("template layer {} holds only input and output".format(layer), ok, detail)
    main_kinds = [node.get_class().get_name() for node in nodes_of(template, "AnimGraph")]
    check("template main graph holds only the output", main_kinds == ["AnimGraphNode_Root"], str(main_kinds))

    up_to_date = (unreal.BlueprintStatus.BS_UP_TO_DATE, unreal.BlueprintStatus.BS_UP_TO_DATE_WITH_WARNINGS)
    for name, layers in (("ABP_Verify_Both", ["RBF", "KWI"]), ("ABP_Verify_RBF", ["RBF"]),
                         ("ABP_Verify_KWI", ["KWI"]), ("ABP_Verify_NoLayer", [])):
        if toolset_class is not None:
            made = toolset_class.create_anim_blueprint_from_template(FOLDER, name, skeleton_b, layers)
        else:
            made = core.create_anim_blueprint_from_template(FOLDER, name, skeleton_b, layers)
        check("{} created".format(name), isinstance(made, unreal.AnimBlueprint))
        check("{} skeleton".format(name), made.get_editor_property("target_skeleton") == skeleton_b)
        check("{} layers".format(name), core.layer_names(made) == layers, str(core.layer_names(made)))
        check("{} compiled".format(name), made.get_editor_property("status") in up_to_date)
        for layer in layers:
            ok, detail = layer_is_passthrough(made, layer)
            check("{} layer {} holds only input and output".format(name, layer), ok, detail)
        check("{} saves".format(name), unreal.EditorAssetLibrary.save_asset(FOLDER + "/" + name, False))
    check("template untouched", template.get_editor_property("target_skeleton") == skeleton_a
          and core.layer_names(template) == ["RBF", "KWI"])

    error = raises(lambda: core.create_anim_blueprint_from_template(FOLDER, "ABP_Verify_Bad", skeleton_b, ["RBF", "XYZ"]))
    check("unknown layer rejected", error is not None and "XYZ" in error, str(error))
    check("nothing created for unknown layer", not unreal.EditorAssetLibrary.does_asset_exist(FOLDER + "/ABP_Verify_Bad"))
    error = raises(lambda: core.create_anim_blueprint_from_template(FOLDER, "ABP_Verify_Both", skeleton_b, []))
    check("template tool does not overwrite", error is not None and "already exists" in error, str(error))
    check("template tool rejects None skeleton",
          raises(lambda: core.create_anim_blueprint_from_template(FOLDER, "ABP_Verify_None2", None, [])) is not None)
    # 실패하면 복제본을 지우는가 - 스켈레톤 자리에 다른 타입을 넣어 복제 뒤에 실패시킨다
    error = raises(lambda: core.create_anim_blueprint_from_template(FOLDER, "ABP_Verify_Rollback", mesh_a, []))
    check("failure after duplicate raises", error is not None, str(error)[:120])
    check("failed copy is removed", not unreal.EditorAssetLibrary.does_asset_exist(FOLDER + "/ABP_Verify_Rollback"))

    say("SUMMARY {}/{} passed".format(sum(RESULTS), len(RESULTS)))


try:
    main()
except Exception:
    say("FAIL exception\n{}".format(traceback.format_exc()))
