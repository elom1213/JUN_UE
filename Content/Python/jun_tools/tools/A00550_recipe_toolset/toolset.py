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
#   툴의 이름 · 인자 · 설명을 바꿨을 때만 에디터 재시작이 필요하다.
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
                skeleton: unreal.Skeleton) -> unreal.AnimBlueprint:
            """Creates an empty Anim Blueprint with a target skeleton.

            The AnimGraph holds only the Output Pose node. The asset is neither
            compiled nor saved. Raises if an asset already exists at
            folder_path/asset_name - nothing is overwritten.

            Args:
                folder_path: Content folder that will hold the asset, e.g. /Game/Folder.
                asset_name: Name of the new Anim Blueprint.
                skeleton: Target skeleton.

            Returns:
                The Anim Blueprint that was created.
            """
            return _core().create_anim_blueprint(folder_path, asset_name, skeleton)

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
