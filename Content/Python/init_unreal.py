# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# JUNTools plugin entry point.
#
# 언리얼은 활성화된 플러그인의 `Content/Python` 폴더를 sys.path 에 추가하고,
# 그 안의 `init_unreal.py` 를 에디터 시작 시 자동 실행한다.
# 마야에서 `__dragDrop_A000XX.py` 로 셸프 버튼을 설치하던 것과 같은 자리다.
#
# 여기서는 메뉴만 등록하고 실제 툴 모듈은 건드리지 않는다(지연 로딩).
# 툴 하나가 임포트 에러를 내도 에디터 부팅과 다른 툴 메뉴가 죽지 않게 하기 위함.

import traceback

import unreal


def _startup():
    from jun_tools import menu, version

    menu.register()
    unreal.log("[JUNTools] {} loaded. See Tools > JUN.".format(version.VERSION))


try:
    _startup()
except Exception:
    # 부팅 중 예외를 삼키지 않고 로그로 남긴다(에디터는 계속 뜨게 둔다).
    unreal.log_error("[JUNTools] startup failed:\n{}".format(traceback.format_exc()))

try:
    # A00530: 지난 세션에서 이름을 바꾼 뒤 지우지 못한 옛 .uasset 정리 (v01.17).
    # 기록 파일이 없으면 아무것도 안 한다. 툴 본체(ui/core)는 임포트하지 않는다.
    from jun_tools.tools.A00530_jun_renamer import leftovers
    leftovers.cleanup_on_startup()
except Exception:
    unreal.log_error("[JUNTools] rename leftover cleanup failed:\n{}".format(traceback.format_exc()))

try:
    # A00540: Setup Tool 이 재시작 뒤로 미룬 일 (콘솔 명령) + 에디터가 꺼진 동안 고친 파일 결과 요약.
    # 기록 파일이 없으면 아무것도 안 한다. 툴 본체(ui/core)는 임포트하지 않는다.
    from jun_tools.tools.A00540_setup_tool import pending
    pending.resume_on_startup()
except Exception:
    unreal.log_error("[JUNTools] setup resume failed:\n{}".format(traceback.format_exc()))

try:
    # A00550: 레시피용 MCP 툴셋 등록 (UE 5.8+ · ToolsetRegistry 플러그인이 켜져 있을 때만).
    # toolset_registry 가 없으면 건너뛴다 - 5.8 미만에서도 나머지 툴은 그대로 뜬다.
    try:
        import toolset_registry  # noqa: F401
    except ImportError:
        pass
    else:
        from jun_tools.tools.A00550_recipe_toolset import toolset as _recipe_toolset
        if _recipe_toolset.register():
            unreal.log("[JUNTools] MCP toolset registered: JunRecipeToolset")
except Exception:
    unreal.log_error("[JUNTools] recipe toolset registration failed:\n{}".format(traceback.format_exc()))
