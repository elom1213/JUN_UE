# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - 도우미 프로세스 (에디터 밖에서 도는 단독 스크립트).
#
#   <engine python.exe> -I helper.py <job.json>
#
# 1) job["pid"] 의 에디터가 끝날 때까지 기다린다 (Restart Now 면 곧, Later 면 사용자가 닫을 때)
# 2) files.apply_edits(job) 로 .uproject / ini 를 고친다 (에디터가 꺼진 상태라 덮어쓰일 걱정이 없다)
# 3) 결과를 job["result_path"] 에 쓴다 → 다음 에디터 시작 때 pending.resume_on_startup() 이 로그에 요약
# 4) job["relaunch"] 면 에디터를 다시 띄운다
#
# `unreal` 을 임포트하지 않는다. 같은 폴더의 files.py 만 쓴다.

import datetime
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import files  # noqa: E402  (같은 폴더)

SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102
SETTLE_SECONDS = 1.0           # 프로세스가 끝난 뒤 파일 핸들이 풀릴 시간


def _log(job, message):
    path = job.get("log_path")
    line = "[{}] {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message)
    if not path:
        print(line)
        return
    try:
        with io.open(path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass


def wait_for_exit(pid, timeout_seconds=None):
    """pid 프로세스가 끝날 때까지 기다린다. 이미 없으면 바로 True. timeout 이면 False."""
    if not pid:
        return True
    if os.name != "nt":
        deadline = None if timeout_seconds is None else time.time() + timeout_seconds
        while True:
            try:
                os.kill(pid, 0)
            except OSError:
                return True
            if deadline is not None and time.time() > deadline:
                return False
            time.sleep(0.5)

    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, int(pid))
    if not handle:
        return True             # 이미 끝났다 (또는 접근 불가 - 그 경우에도 기다릴 방법이 없다)
    try:
        milliseconds = 0xFFFFFFFF if timeout_seconds is None else int(timeout_seconds * 1000)
        return kernel32.WaitForSingleObject(handle, milliseconds) != WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def relaunch(job):
    exe = job.get("editor_exe")
    project = job.get("project_file")
    if not exe or not os.path.isfile(exe):
        _log(job, "relaunch skipped - editor not found: {}".format(exe))
        return False
    flags = 0
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([exe, project], creationflags=flags, close_fds=True)
    _log(job, "relaunched: {} {}".format(exe, project))
    return True


def run(job_path):
    job = files.read_json(job_path)
    _log(job, "waiting for editor pid {} to exit ...".format(job.get("pid")))
    if not wait_for_exit(job.get("pid"), job.get("wait_seconds")):
        _log(job, "timed out - nothing changed.")
        return 2
    time.sleep(job.get("settle_seconds", SETTLE_SECONDS))

    # Apply 를 여러 번 눌러 도우미가 여럿 떠 있어도 마지막 job 파일을 기준으로 한다 (편집은 멱등).
    if os.path.isfile(job_path):
        job = files.read_json(job_path)
    results = files.apply_edits(job)
    for label, ok, message in results:
        _log(job, "{} {} - {}".format("OK  " if ok else "FAIL", label, message))

    result_path = job.get("result_path")
    if result_path:
        with io.open(result_path, "w", encoding="utf-8") as handle:
            json.dump({"profile": job.get("profile"),
                       "time": datetime.datetime.now().isoformat(),
                       "results": [{"label": l, "ok": ok, "message": m} for l, ok, m in results]},
                      handle, indent=2, ensure_ascii=False)
    try:
        os.remove(job_path)
    except OSError:
        pass

    if job.get("relaunch"):
        relaunch(job)
    return 0 if all(ok for _l, ok, _m in results) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: helper.py <job.json>")
        sys.exit(64)
    sys.exit(run(sys.argv[1]))
