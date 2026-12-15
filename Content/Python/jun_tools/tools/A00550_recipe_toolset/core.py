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
#   - 프리뷰 메시는 파이썬으로 지정할 수 없다. UAnimBlueprint::SetPreviewMesh 는 UFUNCTION 이 아니고,
#     프로퍼티 PreviewSkeletalMesh 는 편집 지정자가 없어 set_editor_property 가 "Failed to find property" 로
#     거부한다. 그래서 툴에 preview_mesh 인자를 두지 않는다 (에디터는 스켈레톤의 기본 메시로 미리 본다).
#   - 만들어진 애님 블루프린트의 target_skeleton 은 set_editor_property 로 바뀌고 컴파일도 된다.

import unreal


def asset_path(folder_path, asset_name):
    """폴더 + 이름 → 에셋 경로 (`/Game/Folder/Name`)."""
    return "{}/{}".format(folder_path.rstrip("/"), asset_name)


def create_anim_blueprint(folder_path, asset_name, skeleton):
    """대상 스켈레톤을 지정해 빈 애님 블루프린트를 만든다. 컴파일 · 저장은 하지 않는다.

    같은 경로에 에셋이 이미 있으면 만들지 않고 예외를 낸다 (덮어쓰지 않는다).
    """
    if skeleton is None:
        raise ValueError("skeleton must not be None.")
    path = asset_path(folder_path, asset_name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError("Asset already exists, nothing was created: {}".format(path))

    factory = unreal.AnimBlueprintFactory()
    factory.set_editor_property("target_skeleton", skeleton)
    factory.set_editor_property("parent_class", unreal.AnimInstance.static_class())
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, folder_path.rstrip("/"), unreal.AnimBlueprint, factory)
    if not isinstance(asset, unreal.AnimBlueprint):
        raise RuntimeError("Unable to create an Anim Blueprint at {}".format(path))

    return asset
