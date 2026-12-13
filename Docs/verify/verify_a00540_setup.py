# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - headless verification.
#
# Run against a SCRATCH project only - stage "apply" changes the project's .uproject and
# Saved/Config ini (through the helper process, after the commandlet exits).
#
#   UnrealEditor-Cmd.exe <Scratch>.uproject -PLUGIN="<JUN_UE>/JUNTools.uplugin" ^
#       -run=pythonscript -script="<this file>" -unattended -nosplash -nullrhi -AbsLog="<log>"
#
# Environment variable JUN_A00540_STAGE:
#   (unset) / "basic"  every engine: profiles, versions, file editing, helper, UI build, pending, version gate
#   "apply"            UE 5.8+: evaluate the Claude MCP profile and Apply with "When I close the editor"
#                      → the helper edits the files after this commandlet exits
#   "after"            UE 5.8+: next run - startup resume ran the console step, every step is Done
#
# Then grep the log for "[A00540-VERIFY]".

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

import unreal

TAG = "[A00540-VERIFY]"
RESULTS = []


def say(text):
    unreal.log("{} {}".format(TAG, text))


def check(name, condition, detail=""):
    RESULTS.append(bool(condition))
    say("{} {} {}".format("PASS" if condition else "FAIL", name, detail))


PKG = "jun_tools.tools.A00540_setup_tool"


def _mods():
    import importlib
    return {name: importlib.import_module("{}.{}".format(PKG, name))
            for name in ("files", "profiles", "core", "pending", "ui")}


# ---------------------------------------------------------------------------
# basic
# ---------------------------------------------------------------------------

def test_profiles(m):
    profiles = m["profiles"]
    found, errors = profiles.load_all()
    ids = [p.id for p in found]
    check("profiles load", "claude_mcp" in ids and not errors, "{} errors={}".format(ids, errors))
    mcp = [p for p in found if p.id == "claude_mcp"][0]
    check("claude_mcp has 6 steps", len(mcp.steps) == 6, str(len(mcp.steps)))
    check("version parse", profiles.parse_version("5.8.4-58902052+++UE5+Release-5.8") == (5, 8, 4))
    check("gate 5.7.4 blocked", mcp.engine_problem((5, 7, 4)) is not None, mcp.engine_problem((5, 7, 4)))
    check("gate 5.8.0 ok", mcp.engine_problem((5, 8, 0)) is None)
    check("gate 5.9.1 ok", mcp.engine_problem((5, 9, 1)) is None)
    bad = profiles.validate({"name": "x", "steps": [{"type": "nope"}, {"type": "ini_value", "ini": "a"}]})
    check("validate catches errors", len(bad) >= 2, str(bad))
    check("expand", profiles.expand(["cd /d \"{project_dir}\"", "{unknown}"], {"project_dir": "C:\\P"})
          == ["cd /d \"C:\\P\"", "{unknown}"])
    return mcp


def test_files(m, tmp):
    files = m["files"]
    ini = os.path.join(tmp, "Test.ini")
    with io.open(ini, "w", encoding="ascii", newline="") as handle:
        handle.write("[Other]\r\nA=1\r\n\r\n[/Script/Terminal.TerminalSettings]\r\nFontSize=12\r\n"
                     "StartupCommands=old\r\n\r\n[Last]\r\nB=2\r\n")
    sec = "/Script/Terminal.TerminalSettings"
    changed = files.set_ini_values(ini, sec, "StartupCommands", ["old", "set TERM=x", "cd /d \"C:\\A B\""])
    check("ini array write", changed and files.ini_values(ini, sec, "StartupCommands")
          == ["old", "set TERM=x", "cd /d \"C:\\A B\""])
    check("ini array idempotent", not files.set_ini_values(ini, sec, "StartupCommands",
                                                         ["old", "set TERM=x", "cd /d \"C:\\A B\""]))
    raw = open(ini, "rb").read()
    check("ini keeps CRLF + other sections", b"\r\n" in raw and b"[Other]\r\nA=1" in raw
          and b"FontSize=12" in raw and b"[Last]\r\nB=2" in raw)
    files.set_ini_values(ini, "/Script/New.Section", "bFlag", ["True"])
    check("ini new section", files.ini_values(ini, "/Script/New.Section", "bFlag") == ["True"])

    # UTF-16 (언리얼이 비ASCII 를 만나면 쓰는 형식) 유지 + 한글 값
    u16 = os.path.join(tmp, "U16.ini")
    with io.open(u16, "w", encoding="utf-16", newline="") as handle:
        handle.write(u"[S]\r\nK=\uac12\r\n")
    files.set_ini_values(u16, "S", "K2", [u"cd /d \"H:\\\ud504\ub85c\uc81d\ud2b8\""])
    check("ini utf-16 kept", open(u16, "rb").read().startswith(b"\xff\xfe")
          and files.ini_values(u16, "S", "K2") == [u"cd /d \"H:\\\ud504\ub85c\uc81d\ud2b8\""])
    # ASCII 파일에 한글이 새로 들어가면 UTF-8 BOM
    asc = os.path.join(tmp, "Asc.ini")
    with io.open(asc, "w", encoding="ascii", newline="") as handle:
        handle.write("[S]\r\nK=v\r\n")
    files.set_ini_values(asc, "S", "P", [u"\ud55c"])
    check("ini ascii -> utf-8 bom", open(asc, "rb").read().startswith(b"\xef\xbb\xbf")
          and files.ini_values(asc, "S", "P") == [u"\ud55c"])

    up = os.path.join(tmp, "T.uproject")
    with io.open(up, "w", encoding="utf-8", newline="") as handle:
        handle.write('{\r\n\t"FileVersion": 3,\r\n\t"EngineAssociation": "5.8",\r\n\t"Plugins": [\r\n'
                     '\t\t{\r\n\t\t\t"Name": "Terminal",\r\n\t\t\t"Enabled": false\r\n\t\t}\r\n\t]\r\n}\r\n')
    changed = files.enable_plugins(up, ["Terminal", "ModelContextProtocol"])
    data = files.read_json(up)
    check("uproject enable", sorted(changed) == ["ModelContextProtocol", "Terminal"]
          and files.plugin_state(up, "Terminal") and files.plugin_state(up, "ModelContextProtocol")
          and data["EngineAssociation"] == "5.8", str(changed))
    check("uproject backup", os.path.isfile(up + ".bak") and '"Enabled": false' in open(up + ".bak").read())
    check("uproject idempotent", files.enable_plugins(up, ["Terminal"]) == [])
    check("uproject tabs", "\n\t\"FileVersion\"" in open(up).read())
    return up, ini


def test_helper(m, tmp, up, ini):
    core = m["core"]
    job = os.path.join(tmp, "job.json")
    result = os.path.join(tmp, "result.json")
    with io.open(job, "w", encoding="utf-8") as handle:
        json.dump({"profile": "T", "pid": 0, "project_file": up, "relaunch": False,
                   "result_path": result, "log_path": os.path.join(tmp, "helper.log"), "settle_seconds": 0,
                   "edits": [{"kind": "enable_plugins", "plugins": ["AllToolsets"], "label": "p"},
                             {"kind": "ini", "path": ini, "section": "S2", "key": "K", "values": ["1", "2"],
                              "label": "i"}]}, handle)
    python = core.interpreter()
    check("engine python found", python is not None, str(python))
    script = os.path.join(os.path.dirname(core.__file__), "helper.py")
    code = subprocess.call([python, "-I", script, job], cwd=tmp)
    data = json.load(open(result)) if os.path.isfile(result) else {}
    check("helper ran", code == 0 and len(data.get("results", [])) == 2, "exit={} {}".format(code, data))
    check("helper edits", m["files"].plugin_state(up, "AllToolsets")
          and m["files"].ini_values(ini, "S2", "K") == ["1", "2"])
    check("helper removed job", not os.path.isfile(job))

    # 살아 있는 프로세스를 기다리는지: 2 초 자는 프로세스의 pid 를 준다.
    sleeper = subprocess.Popen([python, "-I", "-c", "import time; time.sleep(2)"])
    with io.open(job, "w", encoding="utf-8") as handle:
        json.dump({"profile": "T", "pid": sleeper.pid, "project_file": up, "edits": [],
                   "result_path": result, "settle_seconds": 0}, handle)
    start = time.time()
    subprocess.call([python, "-I", script, job], cwd=tmp)
    check("helper waits for pid", time.time() - start >= 1.5, "{:.1f}s".format(time.time() - start))


def test_ui(m):
    ui = m["ui"]
    blueprint = unreal.load_asset(ui.EUW_PATH)
    check("EUW loads", blueprint is not None, ui.EUW_PATH)
    root = unreal.new_object(unreal.VerticalBox)
    view = ui.build(root)
    check("UI builds", view is not None and view.current() is not None and root.get_children_count() == 1)
    check("UI rows = steps", view.rows.get_children_count() == len(view.current().steps),
          str(view.rows.get_children_count()))
    say("status text: {}".format(view.status.get_text()))
    return view


def test_pending(m):
    pending = m["pending"]
    pending.save("T", [{"label": "noop", "command": "stat none", "check_file": "", "requires_plugins": []},
                       {"label": "never", "command": "stat none", "check_file": "",
                        "requires_plugins": ["__NoSuchPlugin__"]}])
    results = pending.run_pending()
    check("pending runs ready step", results[0][1] is True and results[1][1] is False, str(results))
    left = pending.load()
    check("pending keeps waiting step", left and len(left["steps"]) == 1 and left["attempts"] == 1)
    pending.run_pending()
    pending.run_pending()
    check("pending gives up after 3", pending.load() is None)


def test_gate(m, mcp):
    core = m["core"]
    current = core.engine_version()
    say("engine {}".format(current))
    if current >= (5, 8, 0):
        return
    before = open(core.project_file(), "rb").read()
    code, messages = core.apply(mcp, lambda plan: core.RESTART_LATER)
    check("below 5.8: apply blocked", code == "blocked", "{} {}".format(code, messages))
    check("below 5.8: .uproject untouched", open(core.project_file(), "rb").read() == before)


def basic():
    m = _mods()
    tmp = tempfile.mkdtemp(prefix="a00540_")
    try:
        mcp = test_profiles(m)
        up, ini = test_files(m, tmp)
        test_helper(m, tmp, up, ini)
        test_ui(m)
        test_pending(m)
        test_gate(m, mcp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# 5.8 end to end
# ---------------------------------------------------------------------------

def _mcp(m):
    return [p for p in m["profiles"].load_all()[0] if p.id == "claude_mcp"][0]


def stage_apply():
    m = _mods()
    core = m["core"]
    statuses = core.evaluate(_mcp(m))
    for s in statuses:
        say("before: {:<15} {} ({})".format(s.state, s.label, s.detail))
    check("before: something to do", any(s.state == core.TODO for s in statuses))
    code, messages = core.apply(_mcp(m), lambda plan: core.RESTART_LATER)
    check("apply -> later", code == "later", "{} {}".format(code, messages))
    folder = os.path.join(core.saved_dir(), "JUNTools")
    check("job written", os.path.isfile(os.path.join(folder, "setup_job.json")))
    check("pending written", os.path.isfile(os.path.join(folder, "setup_pending.json")))


def stage_after():
    m = _mods()
    core = m["core"]
    folder = os.path.join(core.saved_dir(), "JUNTools")
    check("helper result consumed at startup", not os.path.isfile(os.path.join(folder, "setup_result.json")))
    check("pending consumed at startup", not os.path.isfile(os.path.join(folder, "setup_pending.json")))
    log_path = os.path.join(folder, "setup_helper.log")
    say("helper log:\n" + (open(log_path, encoding="utf-8").read() if os.path.isfile(log_path) else "(none)"))
    statuses = core.evaluate(_mcp(m))
    for s in statuses:
        say("after: {:<15} {} ({})".format(s.state, s.label, s.detail))
    check("after: all done", all(s.state == core.DONE for s in statuses))
    found, value = core.live_value("/Script/Terminal.TerminalSettings", "StartupCommands")
    check("startup commands = 3 lines", found and len(value) == 3, str(value))
    check(".mcp.json", os.path.isfile(os.path.join(core.project_dir(), ".mcp.json")))
    code, _messages = core.apply(_mcp(m), lambda plan: core.RESTART_LATER)
    check("apply again -> nothing", code == "nothing", code)


def main():
    stage = os.environ.get("JUN_A00540_STAGE", "basic")
    say("stage {} on {}".format(stage, unreal.SystemLibrary.get_engine_version()))
    try:
        {"basic": basic, "apply": stage_apply, "after": stage_after}[stage]()
    except Exception:
        RESULTS.append(False)
        say("FAIL exception\n" + traceback.format_exc())
    say("RESULT {}/{} passed".format(sum(RESULTS), len(RESULTS)))


main()
