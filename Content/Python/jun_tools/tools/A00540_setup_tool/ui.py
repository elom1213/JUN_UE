# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - 도킹 탭 UI.
#
# EUW `/JUNTools/A00540_setup_tool/EUW_SetupTool` (UE 5.4 저장, 탭 제목 `JUN Setup Tool`) 의 루트는
# 변수로 노출된 VerticalBox `Root` 하나다. 화면은 실행 중에 공용 헬퍼(widgets/umg.py · menu_bar.py)로 조립한다
# (A00530 ui_tab.py 와 같은 방식). EUW 를 못 띄우면(헤드리스 등) 확인 창으로 대신한다.
#
#   ┌ Help ▾ ─────────────────────────────────────────┐
#   │ Profile: [Claude MCP ▼]   UE 5.8+                │
#   │ <description>                                    │
#   │ ┌ steps ─────────────────────────────────────┐   │
#   │ │ Done            Enable plugin: Unreal MCP   │   │
#   │ │ To do           Editor Preferences: ...     │   │
#   │ └─────────────────────────────────────────────┘  │
#   │ [Check] [Apply]                 [Delete Profile] │
#   │ <status>                                         │
#   └──────────────────────────────────────────────────┘
#
# 버튼 콜백은 `_ui()` 로 지금 sys.modules 의 이 모듈 함수를 부른다 → DEV_MODE 리로드 뒤에도 최신 코드가 돈다.
# UI 문자열은 영어만 (전역 규칙 6장).

import importlib
import os
import sys
import types

import unreal

from . import core, profiles
from jun_tools.widgets import menu_bar, tool_menu, umg

TITLE = "JUN Setup Tool"
EUW_PATH = "/JUNTools/A00540_setup_tool/EUW_SetupTool"
EUW_ROOT = "Root"

STATE_COLORS = {
    core.DONE: unreal.LinearColor(0.35, 0.85, 0.35, 1.0),
    core.TODO: unreal.LinearColor(0.95, 0.75, 0.2, 1.0),
    core.RESTART: unreal.LinearColor(0.45, 0.7, 1.0, 1.0),
    core.AFTER_RESTART: unreal.LinearColor(0.45, 0.7, 1.0, 1.0),
    core.BLOCKED: umg.COLOR_ERROR,
}
STATE_SAMPLES = [(state, True) for state in STATE_COLORS]

_SESSION_MODULE = "_jun_tools_session"


def _session():
    module = sys.modules.get(_SESSION_MODULE)
    if module is None:
        module = types.ModuleType(_SESSION_MODULE)
        sys.modules[_SESSION_MODULE] = module
    return module.__dict__.setdefault("A00540", {
        "view": None,          # 지금 탭의 View (버튼 위젯을 붙잡아 GC 에서 지킨다)
        "profile_id": None,    # 마지막으로 고른 프로파일
    })


_state = _session()


def _ui():
    return importlib.import_module(__name__)


# ---------------------------------------------------------------------------
# 대화 상자
# ---------------------------------------------------------------------------

def _confirm(message):
    """예/아니오. 헤드리스(-unattended)에서는 기본값 NO 가 즉시 돌아온다."""
    answer = unreal.EditorDialog.show_message(TITLE, message, unreal.AppMsgType.YES_NO,
                                              unreal.AppReturnType.NO)
    return answer == unreal.AppReturnType.YES


def ask_restart(plan):
    """재시작이 필요할 때 묻는다. Yes = 지금 재시작, No = 에디터를 닫을 때, Cancel = 중단."""
    lines = ["'{}' needs an editor restart.".format(plan.profile.name), ""]
    for status in plan.statuses:
        if status.state in (core.TODO, core.RESTART, core.AFTER_RESTART):
            lines.append("  - {}  ({})".format(status.label, status.detail))
    lines += ["",
              "Yes: save your work and restart the editor now",
              "No: apply the changes when you close the editor yourself",
              "Cancel: change nothing"]
    answer = unreal.EditorDialog.show_message(TITLE, "\n".join(lines), unreal.AppMsgType.YES_NO_CANCEL,
                                              unreal.AppReturnType.CANCEL)
    if answer == unreal.AppReturnType.YES:
        return core.RESTART_NOW
    if answer == unreal.AppReturnType.NO:
        return core.RESTART_LATER
    return core.CANCEL


# ---------------------------------------------------------------------------
# 화면
# ---------------------------------------------------------------------------

class View(object):
    def __init__(self):
        self.keep = []
        self.root = None
        self.profiles = []
        self.load_errors = []
        self.combo = None
        self.range_text = None
        self.description = None
        self.errors_text = None
        self.rows = None
        self.apply_button = None
        self.delete_button = None
        self.status = None
        self.menu_bar = None
        self.statuses = []

    def current(self):
        if not self.profiles:
            return None
        index = self.combo.get_selected_index() if self.combo else 0
        return self.profiles[max(0, min(index, len(self.profiles) - 1))]


def _wrap(widget):
    try:
        widget.set_auto_wrap_text(True)
    except Exception:
        pass
    return widget


def build(root):
    """root(VerticalBox)를 비우고 화면을 조립한다. 반환: View."""
    view = View()
    view.root = root
    root.clear_children()
    view.profiles, view.load_errors = profiles.load_all()

    body = unreal.new_object(unreal.VerticalBox)

    # ── 프로파일 선택 ──────────────────────────────────────────────────────
    names = [profile.name for profile in view.profiles] or ["(no profiles)"]
    index = 0
    for i, profile in enumerate(view.profiles):
        if profile.id == _state.get("profile_id"):
            index = i
    view.combo = umg.combo(names, index)
    umg.connect(view.keep, view.combo, "on_selection_changed",
                lambda item, how: _ui().on_profile_changed())
    view.range_text = umg.text("", umg.COLOR_DIM)
    umg.add(body, umg.row(umg.fixed(umg.text("Profile:", bold=True)), umg.fixed(view.combo),
                          umg.fixed(view.range_text, padding=(8, 1, 2, 1))),
            padding=(5, 4, 5, 2))

    view.description = _wrap(umg.text(""))
    umg.add(body, view.description, padding=(7, 2, 7, 4))

    view.errors_text = _wrap(umg.text("", umg.COLOR_ERROR))
    umg.add(body, view.errors_text, padding=(7, 0, 7, 0))

    # ── 단계 목록 ──────────────────────────────────────────────────────────
    view.rows = unreal.new_object(unreal.EditorUtilityScrollBox)
    umg.add(body, umg.panel(view.rows, umg.COLOR_LIST), weight=1.0, padding=(5, 2, 5, 2))

    # ── 버튼 ──────────────────────────────────────────────────────────────
    check = umg.button(view.keep, "Check", lambda: _ui().on_check(),
                       "Check every step of this profile. Changes nothing.")
    view.apply_button = umg.button(view.keep, "Apply", lambda: _ui().on_apply(),
                                   "Apply the steps that are not done yet.")
    view.delete_button = umg.button(view.keep, "Delete Profile", lambda: _ui().on_delete(),
                                    "Delete this profile file. Settings already applied stay as they are.")
    umg.add(body, umg.row(umg.fixed(check), umg.fixed(view.apply_button),
                          umg.stretch(umg.text("")), umg.fixed(view.delete_button)),
            padding=(5, 2, 5, 2))

    view.status = _wrap(umg.text("", umg.COLOR_DIM))
    umg.add(body, view.status, padding=(7, 2, 7, 6))

    # ── 메뉴 바 (공용) ────────────────────────────────────────────────────
    view.menu_bar = menu_bar.MenuBar(view.keep, tool_menu.tool_name_from_module(__name__))
    umg.add(root, view.menu_bar.wrap(body), weight=1.0, padding=(0, 0, 0, 0))

    _state["view"] = view
    refresh(view)
    return view


def _fill_rows(view, statuses):
    view.rows.clear_children()
    for status in statuses:
        state = umg.text(status.state, STATE_COLORS.get(status.state), bold=True)
        cells = [umg.fixed(umg.fit_width(state, STATE_SAMPLES), padding=(4, 2, 10, 2)),
                 umg.fixed(umg.text(status.label), padding=(2, 2, 10, 2)),
                 umg.stretch(umg.text(status.detail, umg.COLOR_DIM, clip=True), padding=(2, 2, 4, 2))]
        view.rows.add_child(umg.row(*cells))


def refresh(view=None, message=None):
    """고른 프로파일을 다시 검사해 화면을 채운다."""
    view = view or _state.get("view")
    if view is None:
        return None
    errors = ["Invalid profile {}: {}".format(name, error) for name, error in view.load_errors]
    view.errors_text.set_text("\n".join(errors))
    view.errors_text.set_visibility(unreal.SlateVisibility.VISIBLE if errors
                                    else unreal.SlateVisibility.COLLAPSED)

    profile = view.current()
    if profile is None:
        view.range_text.set_text("")
        view.description.set_text("No profiles in {}".format(profiles.PROFILE_DIR))
        view.rows.clear_children()
        view.apply_button.set_is_enabled(False)
        view.delete_button.set_is_enabled(False)
        view.status.set_text(message or "")
        view.statuses = []
        return view

    _state["profile_id"] = profile.id
    view.description.set_text(profile.description)
    problem = profile.engine_problem(core.engine_version())
    view.range_text.set_text(profile.engine_range_text())
    view.range_text.set_color_and_opacity(umg.color(umg.COLOR_ERROR if problem else umg.COLOR_DIM))
    view.delete_button.set_is_enabled(True)

    view.statuses = core.evaluate(profile)
    _fill_rows(view, view.statuses)
    plan = core.Plan(profile, view.statuses)
    view.apply_button.set_is_enabled(not problem and not plan.blocked and not plan.nothing_to_do)

    if message is None:
        if problem:
            message = problem + ". This profile cannot be applied here."
        elif plan.blocked:
            message = "Some steps cannot be done here (Blocked)."
        elif plan.nothing_to_do:
            message = "All steps are done."
        elif plan.needs_restart:
            message = "Apply will need an editor restart."
        else:
            message = "Ready to apply."
    view.status.set_text(message)
    return view


# ---------------------------------------------------------------------------
# 이벤트
# ---------------------------------------------------------------------------

def on_profile_changed():
    refresh()


def on_check():
    view = refresh()
    if view and view.current():
        core.log("checked '{}': {}".format(view.current().name, ", ".join(
            "{}={}".format(s.label, s.state) for s in view.statuses)))


def on_apply(ask=None, quit_editor=None):
    view = _state.get("view")
    profile = view.current() if view else None
    if profile is None:
        return None
    code, messages = core.apply(profile, ask or ask_restart, quit_editor)
    text = " ".join(messages)
    (core.log if code in ("done", "nothing", "later", "restart") else core.warn)(
        "'{}' {}: {}".format(profile.name, code, text))
    if code != "restart":
        refresh(view, text)
    return code


def on_delete(confirm=None):
    view = _state.get("view")
    profile = view.current() if view else None
    if profile is None:
        return False
    question = ("Delete profile '{}'?\n\n{}\n\nSettings already applied by this profile stay as they are."
                .format(profile.name, profile.path))
    if not (confirm or _confirm)(question):
        return False
    profiles.delete(profile)
    core.log("deleted profile '{}' ({}).".format(profile.name, os.path.basename(profile.path)))
    _state["profile_id"] = None
    build(view.root)
    return True


# ---------------------------------------------------------------------------
# 열기
# ---------------------------------------------------------------------------

def _variable(widget, name):
    try:
        return widget.get_editor_property(name)
    except Exception:
        return None


def fill_tab(widget):
    """탭 위젯 안을 채운다. 반환: View 또는 None. 검증 스크립트도 이 함수를 부른다."""
    root = _variable(widget, EUW_ROOT)
    if root is None:
        core.warn("{} has no '{}' widget variable.".format(EUW_PATH, EUW_ROOT))
        return None
    return build(root)


def show():
    """도킹 탭으로 연다. 탭을 못 띄우면 확인 창으로. 반환: "tab" / "dialog"."""
    blueprint = unreal.load_asset(EUW_PATH)
    widget = None
    if blueprint is None:
        core.warn("{} not found - using dialog windows instead.".format(EUW_PATH))
    else:
        subsystem = unreal.get_editor_subsystem(unreal.EditorUtilitySubsystem)
        # 같은 에셋이면 탭 ID 가 같아 새 탭을 만들지 않고 기존 탭을 띄운다.
        widget = subsystem.spawn_and_register_tab(blueprint)
        if widget is None:
            widget = subsystem.find_utility_widget_from_blueprint(blueprint)
    if widget is not None and fill_tab(widget) is not None:
        return "tab"
    show_dialog()
    return "dialog"


def show_dialog():
    """EUW 를 쓸 수 없을 때의 대체 경로: 프로파일마다 상태를 보여 주고 적용할지 묻는다."""
    found, errors = profiles.load_all()
    for name, error in errors:
        core.warn("invalid profile {}: {}".format(name, error))
    for profile in found:
        statuses = core.evaluate(profile)
        lines = ["{}  [{}]".format(profile.name, profile.engine_range_text()), profile.description, ""]
        lines += ["  {:<15} {}  ({})".format(s.state, s.label, s.detail) for s in statuses]
        problem = profile.engine_problem(core.engine_version())
        if problem:
            unreal.EditorDialog.show_message(TITLE, "\n".join(lines + ["", problem]),
                                             unreal.AppMsgType.OK, unreal.AppReturnType.OK)
            continue
        if _confirm("\n".join(lines + ["", "Apply this profile?"])):
            code, messages = core.apply(profile, ask_restart)
            core.log("'{}' {}: {}".format(profile.name, code, " ".join(messages)))
            if code == "restart":
                return
