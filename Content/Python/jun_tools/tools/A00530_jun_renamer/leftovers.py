# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00530 JUN_Renamer - 이름 변경 뒤 디스크에 남은 옛 .uasset 정리 (v01.17).
#
# 증상 (2026-12-13, UE 5.8.4 / Windows 10): file_01 에 _test 를 Insert 하면 file_01 과 file_01_test 가
# 둘 다 남는다. 원인은 엔진 쪽이다 - FAssetRenameManager 는 옛 패키지를 ObjectTools::
# CleanupAfterSuccessfulDelete 로 지우는데, 옛 패키지를 무언가가 아직 참조하면 삭제를 조용히
# 건너뛴다. 그러면 옛 .uasset 이 남아 에디터를 다시 켜면 옛 이름 에셋이 되살아난다.
# 게다가 그 파일은 옛 패키지의 로더가 쥐고 있어 바로 지울 수도 없다 (WinError 32).
# ResetLoaders 는 파이썬에 노출돼 있지 않다.
#
# 그래서 세 단계로 지운다.
#   1) 즉시 시도 (옛 빈 패키지를 unload 한 뒤 os.remove)
#   2) 실패하면 에디터가 켜져 있는 동안 RETRY_SECONDS 간격으로 다시 시도 (참조가 풀리면 지워진다)
#   3) 그래도 남으면 <Project>/Saved/JUNTools/rename_leftovers.json 에 적어 두고 다음 시작 때 지운다
#      (init_unreal.py → cleanup_on_startup). 안전장치: 새 이름 파일이 있고, 옛 파일이 기록한 뒤로
#      바뀌지 않았을 때만 지운다.
#
# 이 모듈은 에디터 시작 때 임포트되므로 unreal · 표준 라이브러리 말고는 의존하지 않는다.

import json
import os

import unreal

LOG_PREFIX = "[JUNTools] Renamer:"
RETRY_SECONDS = 2.0
RETRY_LIMIT_SECONDS = 120.0

_retry = {"handle": None, "elapsed": 0.0, "since": 0.0}


def _log(message):
    unreal.log("{} {}".format(LOG_PREFIX, message))


def _warn(message):
    unreal.log_warning("{} {}".format(LOG_PREFIX, message))


def _store_path():
    saved = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
    return os.path.join(saved, "JUNTools", "rename_leftovers.json")


def _load():
    try:
        with open(_store_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _write(entries):
    path = _store_path()
    try:
        if not entries:
            if os.path.isfile(path):
                os.remove(path)
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(entries, handle, indent=1)
    except OSError as error:
        _warn("could not write {}: {}".format(path, error))


def _rescan(filename):
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_modified_asset_files([filename])
    except Exception:
        pass


def _still_safe(entry):
    """기록할 때와 같은 상황인지: 새 파일이 있고, 옛 파일이 그 뒤로 바뀌지 않았다."""
    old_file, new_file = entry.get("old_file", ""), entry.get("new_file", "")
    if not os.path.isfile(old_file) or not os.path.isfile(new_file):
        return False
    try:
        return abs(os.path.getmtime(old_file) - float(entry.get("old_mtime", -1))) < 1.0
    except OSError:
        return False


def _try_remove(entry):
    """옛 파일을 지워 본다. 반환: 지웠거나 더 할 일이 없으면 True."""
    old_file = entry["old_file"]
    if not os.path.isfile(old_file):
        return True
    if not _still_safe(entry):
        _warn("left {} alone - it changed after the rename.".format(entry.get("old_package")))
        return True
    package = unreal.find_package(entry.get("old_package", ""))
    if package is not None:
        try:
            unreal.EditorLoadingAndSavingUtils.unload_packages([package])
        except Exception:
            pass
    try:
        os.remove(old_file)
    except OSError:
        return False
    _rescan(old_file)
    _log("removed leftover old file {}".format(entry.get("old_package")))
    return True


def remove(old_package, old_file, new_file):
    """이름을 바꾼 뒤 남은 옛 파일을 지운다. 바로 못 지우면 뒤로 미룬다."""
    entry = {
        "old_package": old_package,
        "old_file": old_file,
        "new_file": new_file,
        "old_mtime": os.path.getmtime(old_file),
    }
    if _try_remove(entry):
        return True
    entries = [e for e in _load() if e.get("old_file") != old_file]
    entries.append(entry)
    _write(entries)
    _start_retry()
    _log("{} is still in use - it will be removed when the editor lets go of it "
         "(or on the next editor start).".format(old_package))
    return False


def _flush():
    """미뤄 둔 항목을 한 번씩 시도하고 남은 것만 다시 적는다. 반환: 남은 개수."""
    left = [entry for entry in _load() if not _try_remove(entry)]
    _write(left)
    return len(left)


def _start_retry():
    _retry["elapsed"] = 0.0
    _retry["since"] = 0.0
    if _retry["handle"] is None:
        _retry["handle"] = unreal.register_slate_post_tick_callback(_tick)


def _stop_retry():
    if _retry["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(_retry["handle"])
        _retry["handle"] = None


def _tick(delta):
    _retry["since"] += delta
    _retry["elapsed"] += delta
    if _retry["since"] < RETRY_SECONDS:
        return
    _retry["since"] = 0.0
    try:
        left = _flush()
    except Exception as error:
        _warn("leftover cleanup failed: {}".format(error))
        left = 0
    if left == 0:
        _stop_retry()
    elif _retry["elapsed"] >= RETRY_LIMIT_SECONDS:
        _stop_retry()
        _warn("{} old file(s) are still in use. They will be removed on the next editor start."
              .format(left))


def cleanup_on_startup():
    """에디터 시작 때 지난 세션에서 못 지운 옛 파일을 지운다 (init_unreal.py)."""
    if not _load():
        return
    if _flush():
        _start_retry()
