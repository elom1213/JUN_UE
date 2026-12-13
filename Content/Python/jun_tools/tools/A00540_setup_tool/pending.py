# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - 재시작 뒤 이어서 할 일 (init_unreal.py 가 에디터 시작 때 부른다).
#
#   Saved/JUNTools/setup_pending.json   재시작 뒤 실행할 콘솔 명령 (core.apply 가 쓴다)
#   Saved/JUNTools/setup_result.json    helper.py 가 파일을 고친 결과 (로그에 요약하고 지운다)
#
# 둘 다 없으면 아무것도 하지 않는다. 이 모듈은 시작 때 임포트되므로 unreal · 표준 라이브러리만 쓴다.
# 콘솔 명령은 에디터가 다 뜬 뒤(첫 Slate 틱)에 실행한다. 커맨드렛처럼 Slate 가 없으면 바로 실행한다.

import io
import json
import os

import unreal

LOG_PREFIX = "[JUNTools] Setup:"
PENDING_FILE = "setup_pending.json"
RESULT_FILE = "setup_result.json"
MAX_ATTEMPTS = 3           # 플러그인이 끝내 로드되지 않으면 이만큼 시작한 뒤 포기한다

_tick = {"handle": None}


def _log(message):
    unreal.log("{} {}".format(LOG_PREFIX, message))


def _warn(message):
    unreal.log_warning("{} {}".format(LOG_PREFIX, message))


def _folder():
    saved = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
    return os.path.normpath(os.path.join(saved, "JUNTools"))


def _path(name):
    return os.path.join(_folder(), name)


def _read(name):
    try:
        with io.open(_path(name), "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def _remove(name):
    try:
        os.remove(_path(name))
    except OSError:
        pass


def save(profile_name, steps):
    """재시작 뒤 실행할 콘솔 단계를 적는다. steps 가 비면 기록을 지운다."""
    if not steps:
        _remove(PENDING_FILE)
        return None
    folder = _folder()
    if not os.path.isdir(folder):
        os.makedirs(folder)
    data = {"profile": profile_name, "attempts": 0, "steps": steps}
    with io.open(_path(PENDING_FILE), "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    return _path(PENDING_FILE)


def load():
    return _read(PENDING_FILE)


def report_result():
    """helper 결과를 로그에 요약하고 지운다. 반환: 결과 dict 또는 None."""
    data = _read(RESULT_FILE)
    if not data:
        return None
    results = data.get("results") or []
    ok = sum(1 for item in results if item.get("ok"))
    _log("'{}' file changes: {}/{} applied while the editor was closed.".format(
        data.get("profile"), ok, len(results)))
    for item in results:
        (_log if item.get("ok") else _warn)("  {} - {}".format(item.get("label"), item.get("message")))
    _remove(RESULT_FILE)
    return data


def _enabled_plugins():
    library = getattr(unreal, "PluginBlueprintLibrary", None)
    if library is None:
        return None
    try:
        return set(str(name) for name in library.get_enabled_plugin_names())
    except Exception:
        return None


def run_pending():
    """기록된 콘솔 명령을 실행한다. 반환: [(label, ok, message)]."""
    data = load()
    if not data:
        return []
    loaded = _enabled_plugins()
    results, remaining = [], []
    for step in data.get("steps") or []:
        needs = step.get("requires_plugins") or []
        if loaded is not None and any(name not in loaded for name in needs):
            remaining.append(step)
            results.append((step.get("label"), False, "plugins not loaded yet: {}".format(
                ", ".join(name for name in needs if name not in loaded))))
            continue
        unreal.SystemLibrary.execute_console_command(None, step["command"])
        check_file = step.get("check_file")
        if check_file and not os.path.isfile(check_file):
            remaining.append(step)
            results.append((step.get("label"), False, "{} was not created".format(check_file)))
        else:
            results.append((step.get("label"), True, "ran '{}'".format(step["command"])))

    attempts = int(data.get("attempts") or 0) + 1
    if remaining and attempts < MAX_ATTEMPTS:
        data["steps"], data["attempts"] = remaining, attempts
        with io.open(_path(PENDING_FILE), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
    else:
        _remove(PENDING_FILE)

    done = sum(1 for _label, ok, _message in results if ok)
    _log("'{}' after-restart steps: {}/{} done.".format(data.get("profile"), done, len(results)))
    for label, ok, message in results:
        (_log if ok else _warn)("  {} - {}".format(label, message))
    if remaining and attempts >= MAX_ATTEMPTS:
        _warn("gave up after {} editor starts. Open Tools > JUN > Setup Tool to check.".format(attempts))
    return results


def _on_tick(delta_seconds):
    handle = _tick["handle"]
    _tick["handle"] = None
    if handle is not None:
        unreal.unregister_slate_post_tick_callback(handle)
    try:
        run_pending()
    except Exception as error:
        _warn("after-restart steps failed: {}".format(error))


def _is_commandlet():
    """커맨드렛(-run=...)에서는 Slate 틱이 돌지 않는다."""
    try:
        return "-run=" in unreal.SystemLibrary.get_command_line().lower()
    except Exception:
        return False


def resume_on_startup():
    """init_unreal.py 에서 부른다. 할 일이 없으면 바로 끝난다."""
    report_result()
    if not load():
        return False
    if _is_commandlet():
        run_pending()
    elif _tick["handle"] is None:
        _tick["handle"] = unreal.register_slate_post_tick_callback(_on_tick)
    return True
