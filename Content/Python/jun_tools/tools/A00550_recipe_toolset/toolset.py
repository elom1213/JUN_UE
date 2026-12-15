# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-15
#
# A00550 Recipe Toolset - MCP 툴셋 등록 (UE 5.8+ · ToolsetRegistry 플러그인이 켜져 있을 때만).
#
# init_unreal.py 가 register() 를 부른다. toolset_registry 가 없으면(5.8 미만, 플러그인 꺼짐)
# 이 모듈은 임포트 단계에서 ImportError 를 내고, init_unreal.py 가 그것을 조용히 건너뛴다.
#
# ── 세션당 1 회 등록 ────────────────────────────────────────────────────────
#   `@unreal.uclass()` 를 같은 이름으로 다시 만들면 ensure 가 뜬다 (CLAUDE.md 3장, A00530 과 같은 함정).
#   그래서 툴셋 클래스는 jun_tools 밖의 세션 모듈에 두고 세션당 한 번만 만든다.
#   툴 본문은 호출할 때마다 core 모듈을 다시 찾아 부르므로, core.py 수정은 `Reload JUN Tools` 로 반영된다.
#   툴의 이름 · 인자 · 설명을 바꾸거나 툴을 추가했을 때만 에디터 재시작이 필요하다.
#
#   툴 설명문(독스트링)은 MCP 로 에이전트에게 보이는 문자열이라 영어로 쓴다.

import importlib
import sys
import types

import unreal

import toolset_registry
from toolset_registry.registration import Registration

_SESSION_MODULE = "_jun_tools_session"
_CORE_MODULE = "jun_tools.tools.A00550_recipe_toolset.core"


def _session():
    module = sys.modules.get(_SESSION_MODULE)
    if module is None:
        module = types.ModuleType(_SESSION_MODULE)
        sys.modules[_SESSION_MODULE] = module
    return module.__dict__.setdefault("A00550", {
        "toolset_class": None,   # JunRecipeToolset (세션당 1 회 생성)
        "registration": None,    # toolset_registry Registration
    })


def _core():
    """현재 로드된 core 모듈. 클래스가 이전 모듈에서 만들어졌어도 최신 함수를 부른다."""
    return importlib.import_module(_CORE_MODULE)


def _build_class():
    @unreal.uclass()
    class JunRecipeToolset(unreal.ToolsetDefinition):
        """Asset creation tools used by JUN recipes (JUN_Recipe), e.g. the RIG_A000010 rig setup.

        Depends only on engine features - no project plugin is required.
        """

        @toolset_registry.tool_call
        @staticmethod
        def create_anim_blueprint(
                folder_path: str,
                asset_name: str,
                skeleton: unreal.Skeleton,
                preview_mesh: unreal.SkeletalMesh | None = None) -> unreal.AnimBlueprint:
            """Creates an empty Anim Blueprint with a target skeleton.

            The AnimGraph holds only the Output Pose node. The asset is neither
            compiled nor saved. Raises if an asset already exists at
            folder_path/asset_name - nothing is overwritten.

            Args:
                folder_path: Content folder that will hold the asset, e.g. /Game/Folder.
                asset_name: Name of the new Anim Blueprint.
                skeleton: Target skeleton.
                preview_mesh: Optional preview mesh. It must use the target skeleton.
                    A preview mesh can only be set here, at creation - there is
                    no way to set it on an existing Anim Blueprint.

            Returns:
                The Anim Blueprint that was created.
            """
            return _core().create_anim_blueprint(folder_path, asset_name, skeleton, preview_mesh)

        # MCP(UE 5.8)는 생략 가능한 리스트 인자를 변환하지 못한다 → layers 는 필수 list. 레이어가 없으면 [] 를 준다.
        @toolset_registry.tool_call
        @staticmethod
        def create_anim_blueprint_from_template(
                folder_path: str,
                asset_name: str,
                skeleton: unreal.Skeleton,
                layers: list[str],
                template: unreal.AnimBlueprint | None = None) -> unreal.AnimBlueprint:
            """Creates an Anim Blueprint that already contains empty animation layers.

            Animation layers cannot be created from script, so this duplicates a
            template that holds empty layers, retargets the copy to the skeleton,
            removes every layer that is not listed, and compiles it. The asset is
            not saved. Each kept layer holds an input pose node and an output node
            that are NOT connected - create nodes and connect the pins with the
            Blueprint tools (connect them directly for a pass-through layer).

            The default template has the layers "RBF" (input pose "InPose_RBF")
            and "KWI" (input pose "InPose_KWI"). The main AnimGraph holds only
            the Output Pose node.

            A preview mesh cannot be set on the result (the engine exposes no way
            to do it on a duplicated Anim Blueprint) - the editor previews it with
            the skeleton's default preview mesh.

            Raises if an asset already exists at folder_path/asset_name, or if a
            requested layer is not in the template - nothing is created then.

            Args:
                folder_path: Content folder that will hold the asset, e.g. /Game/Folder.
                asset_name: Name of the new Anim Blueprint.
                skeleton: Target skeleton.
                layers: Names of the layers to keep. Pass [] to keep none.
                template: Optional template Anim Blueprint. Defaults to
                    /JUNTools/A00550_recipe_toolset/ABP_JUN_LayerTemplate.

            Returns:
                The compiled Anim Blueprint that was created.
            """
            return _core().create_anim_blueprint_from_template(
                folder_path, asset_name, skeleton, layers, template)

        @toolset_registry.tool_call
        @staticmethod
        def add_node_comment(node: unreal.EdGraphNode, text: str) -> unreal.EdGraphNode:
            """Adds a title-only comment node right above a graph node.

            The comment is as wide as the node, only as tall as its title bar,
            and sits just above the node - it does not wrap the node and holds
            no nodes. Works in any Blueprint graph, including an AnimGraph and
            animation layers. The Blueprint is neither compiled nor saved.

            Raises if the graph already holds a comment with the same text -
            nothing is created then.

            Args:
                node: The node to label.
                text: The comment text, e.g. Twist.

            Returns:
                The comment node that was created.
            """
            return _core().add_node_comment(node, text)

        @toolset_registry.tool_call
        @staticmethod
        def list_graph_comments(graph: unreal.EdGraph) -> list[str]:
            """Lists the text of every comment node in a graph.

            Comment nodes are not returned by the Blueprint tools' find_nodes.

            Args:
                graph: The graph to read.

            Returns:
                The text of each comment node in the graph.
            """
            return _core().comment_texts(graph)

        @toolset_registry.tool_call
        @staticmethod
        def remove_graph_comment(graph: unreal.EdGraph, text: str) -> int:
            """Removes every comment node with the given text from a graph.

            Raises if the graph holds no comment with that text.

            Args:
                graph: The graph to edit.
                text: Exact text of the comment(s) to remove.

            Returns:
                The number of comment nodes removed.
            """
            return _core().remove_graph_comment(graph, text)

    return JunRecipeToolset


def toolset_class():
    state = _session()
    if state["toolset_class"] is None:
        state["toolset_class"] = _build_class()
    return state["toolset_class"]


def register():
    """툴셋을 등록한다. 레지스트리를 쓸 수 없으면 False."""
    state = _session()
    if state["registration"] is None:
        state["registration"] = Registration([toolset_class()])
    return state["registration"].register()


def unregister():
    state = _session()
    if state["registration"] is not None:
        state["registration"].unregister()
