# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
#
# A00540 Setup Tool - .uproject / ini 파일 편집 (순수 파이썬, `unreal` 의존 없음).
#
# 에디터가 **꺼진 뒤** 도우미 프로세스(helper.py)가 이 모듈로 파일을 고친다. 에디터가 켜져 있는 동안
# EditorPerProjectUserSettings.ini 를 직접 고치면, 에디터가 종료할 때 메모리에 든 설정으로 파일을 다시 써서
# 고친 내용이 사라질 수 있기 때문이다. 그래서 이 모듈은 엔진 파이썬(python.exe)에서 단독으로 돈다.
#
# 실측 (UE 5.8.4, 2026-12-13):
#   - Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini 의 `bAutoStartServer=True` → CDO 에 반영
#   - 배열은 **접두어 없는 줄을 여러 번** (`StartupCommands=a` / `StartupCommands=b`) → 순서대로 반영.
#     `+StartupCommands=` 로 쓰면 이 층(Saved)에서는 빈 배열로 읽혔다.
#   - 값 안의 따옴표 · 역슬래시(`cd /d "H:\..."`)는 그대로 읽힌다 (값이 따옴표로 시작하지 않으면 원문 그대로).
#
# 파일 인코딩: 언리얼은 ANSI 로 못 쓰는 글자가 있으면 UTF-16LE(BOM)로 저장한다. 읽을 때 BOM 을 보고,
# 쓸 때는 원래 인코딩을 지키되 ASCII 가 아닌 글자가 새로 들어가면 UTF-8(BOM)으로 쓴다 (언리얼이 읽는다).

import io
import json
import os
import shutil

BOM_UTF8 = b"\xef\xbb\xbf"
BOM_UTF16LE = b"\xff\xfe"


# ---------------------------------------------------------------------------
# 텍스트 파일 (인코딩 · 줄바꿈 보존)
# ---------------------------------------------------------------------------

class TextFile(object):
    """읽은 파일의 인코딩과 줄바꿈을 기억해 두었다가 같은 방식으로 다시 쓴다."""

    def __init__(self, path):
        self.path = path
        self.encoding = "ascii"
        self.newline = "\r\n"
        self.lines = []
        self.exists = os.path.isfile(path)
        if self.exists:
            self._read()

    def _read(self):
        with open(self.path, "rb") as handle:
            raw = handle.read()
        if raw.startswith(BOM_UTF16LE):
            self.encoding = "utf-16"
            text = raw.decode("utf-16")
        elif raw.startswith(BOM_UTF8):
            self.encoding = "utf-8-sig"
            text = raw[len(BOM_UTF8):].decode("utf-8")
        else:
            try:
                text = raw.decode("ascii")
                self.encoding = "ascii"
            except UnicodeDecodeError:
                try:
                    text = raw.decode("utf-8")
                    self.encoding = "utf-8"
                except UnicodeDecodeError:
                    text = raw.decode("mbcs" if os.name == "nt" else "latin-1")
                    self.encoding = "mbcs" if os.name == "nt" else "latin-1"
        if "\r\n" not in text and "\n" in text:
            self.newline = "\n"
        self.lines = text.replace("\r\n", "\n").split("\n")
        if self.lines and self.lines[-1] == "":
            self.lines.pop()

    def text(self):
        return self.newline.join(self.lines) + self.newline

    def save(self):
        text = self.text()
        encoding = self.encoding
        if encoding in ("ascii", "mbcs", "latin-1"):
            try:
                text.encode("ascii")
                encoding = "ascii"
            except UnicodeEncodeError:
                encoding = "utf-8-sig"
        folder = os.path.dirname(self.path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with io.open(self.path, "w", encoding=encoding, newline="") as handle:
            handle.write(text)


# ---------------------------------------------------------------------------
# ini
# ---------------------------------------------------------------------------

def _section_range(lines, section):
    """[section] 의 (헤더 줄 번호, 다음 섹션 직전 줄 번호 + 1). 없으면 (None, None)."""
    header = "[{}]".format(section)
    start = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if start is None:
            if stripped == header:
                start = i
        elif stripped.startswith("[") and stripped.endswith("]"):
            return start, i
    if start is None:
        return None, None
    return start, len(lines)


def _split(line):
    """`key=value` → (접두어, key, value). 주석 · 빈 줄 · 섹션은 None."""
    stripped = line.strip()
    if not stripped or stripped[0] in ";#[" or "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    prefix = ""
    if key and key[0] in "+-.!":
        prefix, key = key[0], key[1:]
    return prefix, key.strip(), value


def ini_values(path, section, key):
    """파일 한 개(층 하나)에서 section/key 의 값 목록. 접두어 없는 줄과 `+` 줄만 센다."""
    lines = TextFile(path).lines
    start, end = _section_range(lines, section)
    if start is None:
        return []
    found = []
    for line in lines[start + 1:end]:
        parsed = _split(line)
        if parsed and parsed[1] == key and parsed[0] in ("", "+"):
            found.append(parsed[2])
    return found


def set_ini_values(path, section, key, values):
    """section/key 를 values 로 바꾼다 (값 하나면 스칼라, 여럿이면 배열 = 같은 key 를 여러 줄).

    그 섹션 안의 같은 key 줄(접두어 무관)은 모두 지우고, 첫 줄이 있던 자리(없으면 섹션 끝)에 새로 쓴다.
    섹션이 없으면 파일 끝에 만든다. 반환: 파일이 바뀌었으면 True.
    """
    doc = TextFile(path)
    lines = doc.lines
    new_lines = ["{}={}".format(key, value) for value in values]
    start, end = _section_range(lines, section)

    if start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append("[{}]".format(section))
        lines.extend(new_lines)
        lines.append("")
        doc.save()
        return True

    body = lines[start + 1:end]
    kept = []
    insert_at = None
    for line in body:
        parsed = _split(line)
        if parsed and parsed[1] == key:
            if insert_at is None:
                insert_at = len(kept)
            continue
        kept.append(line)
    if insert_at is None:
        # 섹션 끝의 빈 줄 앞에 넣는다.
        insert_at = len(kept)
        while insert_at > 0 and not kept[insert_at - 1].strip():
            insert_at -= 1
    new_body = kept[:insert_at] + new_lines + kept[insert_at:]
    if new_body == body:
        return False
    lines[start + 1:end] = new_body
    doc.save()
    return True


# ---------------------------------------------------------------------------
# .uproject
# ---------------------------------------------------------------------------

def read_json(path):
    with io.open(path, "r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def plugin_state(project_file, plugin):
    """.uproject 의 Plugins 목록에서 plugin 항목의 Enabled 값. 항목이 없으면 None."""
    data = read_json(project_file)
    for entry in data.get("Plugins") or []:
        if entry.get("Name") == plugin:
            return bool(entry.get("Enabled"))
    return None


def enable_plugins(project_file, plugins, backup=True):
    """.uproject 에 plugins 를 Enabled 로 넣는다. 반환: 실제로 바꾼 플러그인 이름 목록.

    JSON 으로 읽고 고쳐서 다시 쓴다(문자열 치환 금지). 들여쓰기는 언리얼과 같은 탭.
    바꿀 게 있으면 먼저 `<name>.uproject.bak` 으로 백업한다.
    """
    data = read_json(project_file)
    entries = data.setdefault("Plugins", [])
    changed = []
    for plugin in plugins:
        for entry in entries:
            if entry.get("Name") == plugin:
                if not entry.get("Enabled"):
                    entry["Enabled"] = True
                    changed.append(plugin)
                break
        else:
            entries.append({"Name": plugin, "Enabled": True})
            changed.append(plugin)
    if not changed:
        return []
    if backup:
        shutil.copyfile(project_file, project_file + ".bak")
    text = json.dumps(data, indent="\t", ensure_ascii=False)
    with io.open(project_file, "w", encoding="utf-8", newline="\r\n") as handle:
        handle.write(text + "\n")
    return changed


# ---------------------------------------------------------------------------
# 작업(job) 적용 - helper.py 와 검증 스크립트가 부른다
# ---------------------------------------------------------------------------

def apply_edits(job):
    """job["edits"] 를 순서대로 적용한다. 반환: [(label, ok, message), ...].

    edit 종류:
      {"kind": "enable_plugins", "plugins": [...], "label": ...}
      {"kind": "ini", "path": ..., "section": ..., "key": ..., "values": [...], "label": ...}
    """
    results = []
    project_file = job.get("project_file")
    for edit in job.get("edits") or []:
        label = edit.get("label") or edit.get("kind")
        try:
            if edit["kind"] == "enable_plugins":
                changed = enable_plugins(project_file, edit["plugins"])
                results.append((label, True, "enabled: {}".format(", ".join(changed)) if changed
                                else "already enabled"))
            elif edit["kind"] == "ini":
                changed = set_ini_values(edit["path"], edit["section"], edit["key"], edit["values"])
                results.append((label, True, "written" if changed else "already set"))
            else:
                results.append((label, False, "unknown edit kind '{}'".format(edit["kind"])))
        except Exception as error:      # 한 단계가 실패해도 나머지는 계속한다
            results.append((label, False, "{}: {}".format(type(error).__name__, error)))
    return results
