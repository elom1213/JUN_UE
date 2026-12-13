# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - 프로파일(JSON) 읽기 · 검사 · 삭제 + 엔진 버전 비교. `unreal` 의존 없음.
#
# 프로파일 = profiles/<id>.json 하나. 형식과 작성 규칙은 Docs/Tools/A00540_SetupTool.md §프로파일 작성 규칙.
# 생성 · 수정은 Claude 가 JSON 을 쓰고, 삭제는 툴의 Delete Profile 버튼(delete())이 한다.

import io
import json
import os
import re

PROFILE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles")

STEP_TYPES = ("enable_plugin", "ini_value", "ini_array_add", "console_command")

# 각 step 종류가 꼭 가져야 하는 키
REQUIRED_KEYS = {
    "enable_plugin": ("plugin",),
    "ini_value": ("ini", "section", "key", "value"),
    "ini_array_add": ("ini", "section", "key", "values"),
    "console_command": ("command",),
}


class ProfileError(Exception):
    pass


class Profile(object):
    def __init__(self, profile_id, path, data):
        self.id = profile_id
        self.path = path
        self.data = data
        self.name = data.get("name") or profile_id
        self.description = data.get("description", "")
        self.min_engine = data.get("min_engine")
        self.max_engine = data.get("max_engine")
        self.steps = data.get("steps") or []

    def engine_problem(self, current):
        """current = (major, minor, patch). 범위를 벗어나면 이유 문자열, 맞으면 None."""
        if self.min_engine and compare(current, parse_version(self.min_engine)) < 0:
            return "Requires UE {}+ (current: {})".format(self.min_engine, format_version(current))
        if self.max_engine and compare(current, parse_version(self.max_engine)) > 0:
            return "Supports up to UE {} (current: {})".format(self.max_engine, format_version(current))
        return None

    def engine_range_text(self):
        if self.min_engine and self.max_engine:
            return "UE {} - {}".format(self.min_engine, self.max_engine)
        if self.min_engine:
            return "UE {}+".format(self.min_engine)
        if self.max_engine:
            return "UE up to {}".format(self.max_engine)
        return "Any UE"


# ---------------------------------------------------------------------------
# 버전
# ---------------------------------------------------------------------------

def parse_version(text):
    """"5.8" / "5.8.4-58902052+++UE5+Release-5.8" → (5, 8, 4). 없는 자리는 0."""
    match = re.match(r"\s*(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(text or ""))
    if not match:
        raise ValueError("not a version: {!r}".format(text))
    return tuple(int(part or 0) for part in match.groups())


def compare(a, b):
    """a < b → -1, 같으면 0, a > b → 1. min_engine "5.8" 은 (5, 8, 0) 이므로 5.8.x 전부를 통과시킨다."""
    a, b = tuple(a)[:3], tuple(b)[:3]
    return (a > b) - (a < b)


def format_version(version):
    return ".".join(str(part) for part in version)


# ---------------------------------------------------------------------------
# 읽기 · 검사 · 삭제
# ---------------------------------------------------------------------------

def validate(data):
    """형식 오류 목록 (비어 있으면 통과)."""
    problems = []
    if not isinstance(data, dict):
        return ["top level must be a JSON object"]
    if not data.get("name"):
        problems.append("missing 'name'")
    for key in ("min_engine", "max_engine"):
        if data.get(key):
            try:
                parse_version(data[key])
            except ValueError:
                problems.append("bad '{}': {!r}".format(key, data[key]))
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        problems.append("'steps' must be a non-empty list")
        return problems
    for i, step in enumerate(steps):
        kind = step.get("type") if isinstance(step, dict) else None
        if kind not in STEP_TYPES:
            problems.append("step {}: unknown type {!r}".format(i + 1, kind))
            continue
        for key in REQUIRED_KEYS[kind]:
            if key not in step:
                problems.append("step {} ({}): missing '{}'".format(i + 1, kind, key))
        if kind == "ini_array_add" and not isinstance(step.get("values"), list):
            problems.append("step {} (ini_array_add): 'values' must be a list".format(i + 1))
    return problems


def load(path):
    with io.open(path, "r", encoding="utf-8-sig") as handle:
        data = json.load(handle)
    problems = validate(data)
    if problems:
        raise ProfileError("; ".join(problems))
    return Profile(os.path.splitext(os.path.basename(path))[0], path, data)


def load_all(folder=None):
    """반환: (프로파일 목록(이름순), [(파일 이름, 오류)])."""
    folder = folder or PROFILE_DIR
    found, errors = [], []
    if not os.path.isdir(folder):
        return found, errors
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".json"):
            continue
        try:
            found.append(load(os.path.join(folder, name)))
        except (OSError, ValueError, ProfileError) as error:
            errors.append((name, str(error)))
    found.sort(key=lambda profile: profile.name.lower())
    return found, errors


def delete(profile):
    """프로파일 파일을 지운다. 이미 적용한 세팅은 되돌리지 않는다 (git 으로 파일 복구 가능)."""
    os.remove(profile.path)


# ---------------------------------------------------------------------------
# 자리표시자
# ---------------------------------------------------------------------------

def expand(value, variables):
    """문자열 안의 {project_dir} 같은 자리표시자를 바꾼다. 리스트는 항목마다. 모르는 이름은 그대로 둔다."""
    if isinstance(value, list):
        return [expand(item, variables) for item in value]
    if not isinstance(value, str):
        return value
    return re.sub(r"\{(\w+)\}", lambda m: variables.get(m.group(1), m.group(0)), value)
