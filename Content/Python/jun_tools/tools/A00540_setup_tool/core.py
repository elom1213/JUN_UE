# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - 프로파일 검사(Check) · 적용(Apply) (unreal 의존).
#
# ── 흐름 ─────────────────────────────────────────────────────────────────────
#   evaluate(profile)   단계마다 상태 계산. 아무것도 바꾸지 않는다.
#   apply(profile)      할 일을 두 갈래로 나눈다
#     - 파일 단계(enable_plugin · ini_value · ini_array_add) → **에디터가 꺼진 뒤** helper.py 가 고친다.
#       켜진 에디터가 EditorPerProjectUserSettings.ini 를 종료 때 다시 써서 직접 고친 내용을 지울 수 있고,
#       플러그인은 어차피 재시작해야 로드되기 때문이다.
#     - 콘솔 단계(console_command) → 필요한 플러그인이 로드돼 있으면 지금, 아니면 pending 에 적어
#       다음 에디터 시작 때 pending.resume_on_startup() 이 실행한다.
#   파일 단계가 있으면 "Restart now / When I close the editor / Cancel" 을 묻는다.
#
# ── 실측 (UE 5.8.4, 2026-12-13) ─────────────────────────────────────────────
#   - ModelContextProtocolSettings · TerminalSettings 는 파이썬 클래스가 없다 → CDO 를 find_object 로,
#     프로퍼티는 C++ 이름(bAutoStartServer · StartupCommands)으로 읽는다. save_config 는 없다.
#   - 설정 화면(ConfigSettingsToolset)은 Editor Preferences 창을 연 적이 있어야 섹션이 등록돼서 쓰지 않는다.
#   - PluginBlueprintLibrary.get_enabled_plugin_names() 로 로드된 플러그인을 안다.
#   - GenerateClientConfig ClaudeCode 는 <Project>/.mcp.json 을 쓴다 (커맨드렛에서도).

import datetime
import io
import json
import os
import subprocess
import sys

import unreal

from . import files, pending, profiles

LOG_PREFIX = "[JUNTools] Setup:"

# 상태 (UI 에 그대로 나간다 - 영어)
DONE = "Done"
TODO = "To do"
RESTART = "Restart needed"        # 파일은 이미 바뀌었고 재시작하면 적용된다
AFTER_RESTART = "After restart"   # 필요한 플러그인이 아직 로드되지 않아 재시작 뒤에 실행된다
BLOCKED = "Blocked"               # 할 수 없다 (플러그인이 이 엔진에 없음 등)

FILE_STEPS = ("enable_plugin", "ini_value", "ini_array_add")

RESTART_NOW = "restart"
RESTART_LATER = "later"
CANCEL = "cancel"


def log(message):
    unreal.log("{} {}".format(LOG_PREFIX, message))


def warn(message):
    unreal.log_warning("{} {}".format(LOG_PREFIX, message))


# ---------------------------------------------------------------------------
# 환경
# ---------------------------------------------------------------------------

def _full(path):
    return os.path.normpath(unreal.Paths.convert_relative_path_to_full(path))


def engine_version():
    return profiles.parse_version(unreal.SystemLibrary.get_engine_version())


def project_file():
    return _full(unreal.Paths.get_project_file_path())


def project_dir():
    return _full(unreal.Paths.project_dir())


def saved_dir():
    return _full(unreal.Paths.project_saved_dir())


def variables():
    """프로파일 문자열의 자리표시자 값."""
    return {
        "project_dir": project_dir(),
        "project_file": project_file(),
        "project_name": os.path.splitext(os.path.basename(project_file()))[0],
        "engine_dir": _full(unreal.Paths.engine_dir()),
    }


def _platform_config_folder():
    if sys.platform.startswith("win"):
        return "WindowsEditor"
    if sys.platform == "darwin":
        return "MacEditor"
    return "LinuxEditor"


def saved_ini_path(ini_name):
    """Saved/Config/<플랫폼>Editor/<ini_name>.ini — 에디터가 사용자 설정을 저장하는 층."""
    return os.path.join(saved_dir(), "Config", _platform_config_folder(), ini_name + ".ini")


def editor_exe():
    folder = {"win32": "Win64", "darwin": "Mac"}.get(sys.platform, "Linux")
    name = "UnrealEditor.exe" if sys.platform.startswith("win") else "UnrealEditor"
    return os.path.join(_full(unreal.Paths.engine_dir()), "Binaries", folder, name)


def interpreter():
    try:
        path = unreal.get_interpreter_executable_path()
        if path and os.path.isfile(path):
            return os.path.normpath(path)
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# 플러그인
# ---------------------------------------------------------------------------

_PLUGIN_INDEX = {}
_PLUGIN_INDEX_BUILT = []
_SKIP_DIRS = {"content", "source", "binaries", "intermediate", "resources", "config", "shaders",
              "saved", "deriveddatacache", "docs", "tests", "test", "thirdparty", ".git"}


def enabled_plugins():
    """지금 로드(활성)된 플러그인 이름 집합. API 가 없으면 None."""
    library = getattr(unreal, "PluginBlueprintLibrary", None)
    if library is None:
        return None
    try:
        return set(str(name) for name in library.get_enabled_plugin_names())
    except Exception:
        return None


def _plugin_index():
    """엔진 · 프로젝트 Plugins 폴더의 .uplugin 이름 → 경로 (세션에 한 번 만든다)."""
    if _PLUGIN_INDEX_BUILT:
        return _PLUGIN_INDEX
    roots = [os.path.join(_full(unreal.Paths.engine_dir()), "Plugins"),
             os.path.join(project_dir(), "Plugins")]
    for root in roots:
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in _SKIP_DIRS]
            for name in names:
                if name.lower().endswith(".uplugin"):
                    _PLUGIN_INDEX.setdefault(name[:-len(".uplugin")], os.path.join(folder, name))
    _PLUGIN_INDEX_BUILT.append(True)
    return _PLUGIN_INDEX


def plugin_exists(name):
    return name in _plugin_index()


# ---------------------------------------------------------------------------
# 설정 오브젝트 (CDO) 읽기
# ---------------------------------------------------------------------------

def _cdo(section):
    """`/Script/Module.Class` → 그 클래스의 CDO. 클래스가 아직 없으면(플러그인 미로드) None."""
    if not section.startswith("/Script/") or "." not in section:
        return None
    module, cls = section.rsplit(".", 1)
    try:
        return unreal.find_object(None, "{}.Default__{}".format(module, cls))
    except Exception:
        return None


def live_value(section, key):
    """(찾았나, 값). 값은 문자열 또는 문자열 리스트."""
    obj = _cdo(section)
    if obj is None:
        return False, None
    try:
        value = obj.get_editor_property(key)
    except Exception:
        return False, None
    if isinstance(value, (bool, int, float, str)):
        return True, str(value)
    try:
        return True, [str(item) for item in value]
    except TypeError:
        return True, str(value)


def _same(a, b):
    return str(a).strip().lower() == str(b).strip().lower()


# ---------------------------------------------------------------------------
# 검사
# ---------------------------------------------------------------------------

class StepStatus(object):
    def __init__(self, index, step, state, detail="", edit=None):
        self.index = index
        self.step = step
        self.state = state
        self.detail = detail
        self.edit = edit                      # 파일 단계: helper 가 적용할 edit (TODO 일 때만)
        self.kind = step.get("type")
        self.label = step.get("label") or "{} {}".format(self.kind, index + 1)


def _eval_plugin(index, step, loaded, uproject):
    name = step["plugin"]
    in_project = files.plugin_state(uproject, name)
    if loaded is not None and name in loaded:
        return StepStatus(index, step, DONE, "loaded")
    if in_project:
        return StepStatus(index, step, RESTART, "enabled in .uproject - restart to load")
    if not plugin_exists(name):
        return StepStatus(index, step, BLOCKED, "plugin '{}' not found in this engine".format(name))
    return StepStatus(index, step, TODO, "will be enabled in .uproject",
                      edit={"kind": "enable_plugins", "plugins": [name], "label": step.get("label")})


def _eval_ini_value(index, step, env):
    target = profiles.expand(step["value"], env)
    path = saved_ini_path(step["ini"])
    found, live = live_value(step["section"], step["key"])
    if found and _same(live, target):
        return StepStatus(index, step, DONE, "{} = {}".format(step["key"], live))
    saved = files.ini_values(path, step["section"], step["key"])
    if saved and _same(saved[-1], target):
        return StepStatus(index, step, RESTART, "saved - restart to apply")
    current = live if found else (saved[-1] if saved else "(not set)")
    return StepStatus(index, step, TODO, "{} -> {}".format(current, target),
                      edit={"kind": "ini", "path": path, "section": step["section"],
                            "key": step["key"], "values": [target], "label": step.get("label")})


def _eval_ini_array(index, step, env):
    targets = profiles.expand(step["values"], env)
    path = saved_ini_path(step["ini"])
    found, live = live_value(step["section"], step["key"])
    saved = files.ini_values(path, step["section"], step["key"])
    if found and isinstance(live, list):
        missing = [value for value in targets if value not in live]
        if not missing:
            return StepStatus(index, step, DONE, "{} entries present".format(len(targets)))
        if all(value in saved for value in targets):
            return StepStatus(index, step, RESTART, "saved - restart to apply")
        base = live
    else:
        missing = [value for value in targets if value not in saved]
        if not missing:
            return StepStatus(index, step, RESTART, "saved - restart to apply")
        base = saved
    return StepStatus(index, step, TODO, "{} of {} missing".format(len(missing), len(targets)),
                      edit={"kind": "ini", "path": path, "section": step["section"],
                            "key": step["key"], "values": list(base) + missing,
                            "label": step.get("label")})


def _eval_console(index, step, env, loaded):
    check_file = step.get("check_file")
    if check_file:
        check_file = os.path.normpath(profiles.expand(check_file, env))
        if os.path.isfile(check_file):
            return StepStatus(index, step, DONE, "{} exists".format(os.path.basename(check_file)))
    needs = step.get("requires_plugins") or []
    if loaded is not None and any(name not in loaded for name in needs):
        return StepStatus(index, step, AFTER_RESTART, "runs after the plugins are loaded")
    return StepStatus(index, step, TODO, step["command"])


def evaluate(profile):
    """[StepStatus, ...]. 아무것도 바꾸지 않는다."""
    env = variables()
    loaded = enabled_plugins()
    uproject = project_file()
    result = []
    for index, step in enumerate(profile.steps):
        kind = step.get("type")
        try:
            if kind == "enable_plugin":
                status = _eval_plugin(index, step, loaded, uproject)
            elif kind == "ini_value":
                status = _eval_ini_value(index, step, env)
            elif kind == "ini_array_add":
                status = _eval_ini_array(index, step, env)
            elif kind == "console_command":
                status = _eval_console(index, step, env, loaded)
            else:
                status = StepStatus(index, step, BLOCKED, "unknown step type")
        except Exception as error:
            status = StepStatus(index, step, BLOCKED, "{}: {}".format(type(error).__name__, error))
        result.append(status)
    return result


# ---------------------------------------------------------------------------
# 적용
# ---------------------------------------------------------------------------

class Plan(object):
    def __init__(self, profile, statuses):
        self.profile = profile
        self.statuses = statuses
        self.edits = [s.edit for s in statuses if s.state == TODO and s.kind in FILE_STEPS]
        self.consoles = [s for s in statuses if s.kind == "console_command" and s.state in (TODO, AFTER_RESTART)]
        self.waiting = [s for s in statuses if s.state == RESTART]
        self.blocked = [s for s in statuses if s.state == BLOCKED]

    @property
    def needs_restart(self):
        return bool(self.edits or self.waiting or any(s.state == AFTER_RESTART for s in self.consoles))

    @property
    def nothing_to_do(self):
        return not (self.edits or self.consoles or self.waiting)


def plan(profile):
    return Plan(profile, evaluate(profile))


def run_console(status, env=None):
    """콘솔 단계 하나 실행. 반환: (ok, message)."""
    env = env or variables()
    command = status.step["command"]
    unreal.SystemLibrary.execute_console_command(None, command)
    check_file = status.step.get("check_file")
    if check_file:
        check_file = os.path.normpath(profiles.expand(check_file, env))
        if not os.path.isfile(check_file):
            return False, "ran '{}' but {} was not created".format(command, check_file)
        return True, "{} created".format(os.path.basename(check_file))
    return True, "ran '{}'".format(command)


def _jobs_dir():
    folder = os.path.join(saved_dir(), "JUNTools")
    if not os.path.isdir(folder):
        os.makedirs(folder)
    return folder


def write_job(profile, edits, relaunch):
    """helper.py 가 읽을 작업 파일을 쓴다. 반환: 경로."""
    folder = _jobs_dir()
    job = {
        "profile": profile.name,
        "pid": os.getpid(),
        "project_file": project_file(),
        "editor_exe": editor_exe(),
        "relaunch": bool(relaunch),
        "edits": edits,
        "result_path": os.path.join(folder, pending.RESULT_FILE),
        "log_path": os.path.join(folder, "setup_helper.log"),
        "created": datetime.datetime.now().isoformat(),
    }
    path = os.path.join(folder, "setup_job.json")
    with io.open(path, "w", encoding="utf-8") as handle:
        json.dump(job, handle, indent=2, ensure_ascii=False)
    return path


def start_helper(job_path):
    """도우미를 에디터와 분리된 프로세스로 띄운다. 반환: Popen 또는 None."""
    python = interpreter()
    if python is None:
        warn("engine python interpreter not found - cannot run the setup helper.")
        return None
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "helper.py")
    flags = 0
    if sys.platform.startswith("win"):
        flags = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED | NEW_PROCESS_GROUP | NO_WINDOW
    return subprocess.Popen([python, "-I", script, job_path], creationflags=flags, close_fds=True,
                            cwd=os.path.dirname(script))


def _save_dirty():
    try:
        return bool(unreal.EditorLoadingAndSavingUtils.save_dirty_packages_with_dialog(True, True))
    except Exception as error:
        warn("could not save dirty packages: {}".format(error))
        return True


def apply(profile, ask, quit_editor=None):
    """프로파일을 적용한다.

    ask(plan) → RESTART_NOW / RESTART_LATER / CANCEL  (재시작이 필요할 때만 묻는다)
    quit_editor: 테스트에서 바꿔 끼운다 (기본 unreal.SystemLibrary.quit_editor)
    반환: (결과 코드, 메시지 목록). 결과 코드: "done" / "restart" / "later" / "cancel" / "blocked" / "nothing"
    """
    current = engine_version()
    problem = profile.engine_problem(current)
    if problem:
        return "blocked", [problem]

    the_plan = plan(profile)
    messages = []
    if the_plan.blocked:
        return "blocked", ["{}: {}".format(s.label, s.detail) for s in the_plan.blocked]
    if the_plan.nothing_to_do:
        return "nothing", ["All steps are already done."]

    if not the_plan.needs_restart:
        env = variables()
        ok_all = True
        for status in the_plan.consoles:
            ok, message = run_console(status, env)
            ok_all = ok_all and ok
            messages.append("{}: {}".format(status.label, message))
            (log if ok else warn)("{} - {}".format(status.label, message))
        return ("done" if ok_all else "failed"), messages

    choice = ask(the_plan)
    if choice not in (RESTART_NOW, RESTART_LATER):
        return "cancel", ["Cancelled. Nothing was changed."]

    # 재시작 뒤에 실행할 콘솔 단계
    env = variables()
    pending.save(profile.name, [
        {"label": s.label, "command": s.step["command"],
         "check_file": os.path.normpath(profiles.expand(s.step["check_file"], env)) if s.step.get("check_file") else "",
         "requires_plugins": s.step.get("requires_plugins") or []}
        for s in the_plan.consoles])

    if the_plan.edits or choice == RESTART_NOW:
        if choice == RESTART_NOW and not _save_dirty():
            return "cancel", ["Cancelled while saving. Nothing was changed."]
        job_path = write_job(profile, the_plan.edits, relaunch=(choice == RESTART_NOW))
        if start_helper(job_path) is None:
            return "failed", ["Could not start the setup helper. See the Output Log."]
        messages.append("{} file change(s) will be applied when the editor closes.".format(len(the_plan.edits)))

    if the_plan.consoles:
        messages.append("{} command(s) will run at the next editor start.".format(len(the_plan.consoles)))

    if choice == RESTART_NOW:
        messages.append("Restarting the editor ...")
        log(" ".join(messages))
        (quit_editor or unreal.SystemLibrary.quit_editor)()
        return "restart", messages

    messages.append("Close and reopen the editor to finish.")
    log(" ".join(messages))
    return "later", messages
