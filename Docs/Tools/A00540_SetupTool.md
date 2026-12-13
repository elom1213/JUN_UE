# A00540 — JUN Setup Tool

언리얼에 하고 싶은 세팅 묶음을 **프로파일**로 저장해 두고, 버튼 하나로 적용한다.
첫 프로파일은 UE 5.8+ 에서 Claude Code 를 Unreal MCP 서버에 붙이는 **`Claude MCP`**.

- **버전**: v01.00 (2026-12-13) — 첫 버전. 프로파일 `Claude MCP`
- **엔진**: 툴 = UE **5.4 이상** (EUW 에셋이 5.4 로 저장돼 있다). 프로파일마다 지원 범위가 따로 있다 (`Claude MCP` = 5.8+)
- **메뉴**: `Tools > JUN > Setup > Setup Tool...`
- **모듈**: `jun_tools/tools/A00540_setup_tool/`
- **프로파일**: `jun_tools/tools/A00540_setup_tool/profiles/*.json`
- **에셋**: `Content/A00540_setup_tool/EUW_SetupTool.uasset` (`/JUNTools/A00540_setup_tool/EUW_SetupTool`, 탭 제목 `JUN Setup Tool`)
- **계획서**: [../Plans/A00540_SetupTool_Plan.md](../Plans/A00540_SetupTool_Plan.md)

---

## 1. 쓰는 법

```
┌ JUN Setup Tool (탭) ─────────────────────────────────────────────┐
│ Help ▾                                                           │
│ Profile: [Claude MCP ▼]   UE 5.8+                                │
│ Use Claude Code with the Unreal MCP server: ...                  │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │ Done           Enable plugin: Unreal MCP        loaded        │ │
│ │ To do          Editor Preferences: Auto ...     False -> True │ │
│ │ After restart  Generate Claude Code client ...  runs after ...│ │
│ └──────────────────────────────────────────────────────────────┘ │
│ [Check] [Apply]                                  [Delete Profile] │
│ Apply will need an editor restart.                               │
└──────────────────────────────────────────────────────────────────┘
```

1. 프로파일을 고르면 단계마다 상태가 보인다. `Check` 는 다시 검사만 한다 (아무것도 바꾸지 않음).
2. `Apply` — 아직 안 된 단계만 적용한다. 다 된 단계는 건드리지 않으므로 **몇 번을 눌러도 결과가 같다.**
3. 플러그인 켜기나 설정 파일 수정이 있으면 재시작을 묻는다.
   - **Yes** — 작업을 저장하고 에디터를 끈 뒤, 파일을 고치고 **에디터를 다시 띄운다**
   - **No** — 지금은 아무것도 안 하고, **에디터를 직접 닫을 때** 파일을 고친다 (다시 여는 건 사용자가)
   - **Cancel** — 아무것도 바꾸지 않는다
4. 다시 뜬 에디터는 시작하자마자 남은 단계(콘솔 명령)를 실행하고 Output Log 에 요약한다:
   `[JUNTools] Setup: 'Claude MCP' after-restart steps: 1/1 done.`
5. `Delete Profile` — 확인 뒤 프로파일 파일을 지운다. **이미 적용한 세팅은 그대로 남는다.**
   실수로 지웠으면 `git checkout -- <파일>` 로 되살린다.

| 상태 | 뜻 |
|------|----|
| `Done` | 이미 적용돼 있다 |
| `To do` | Apply 하면 적용된다 |
| `Restart needed` | 파일은 이미 바뀌었고, 에디터를 재시작하면 반영된다 |
| `After restart` | 필요한 플러그인이 아직 로드되지 않았다. 재시작 뒤 자동으로 실행된다 |
| `Blocked` | 이 엔진에서는 할 수 없다 (예: 플러그인이 엔진에 없음). Apply 가 꺼진다 |

프로파일의 지원 범위 밖 엔진이면(예: 5.7 에서 `Claude MCP`) 이유가 빨갛게 보이고 Apply 가 꺼진다.

---

## 2. 프로파일 `Claude MCP` (UE 5.8+)

| # | 단계 | 실제로 하는 일 |
|---|------|----------------|
| 1 | Enable plugin: Unreal MCP | `.uproject` 에 `ModelContextProtocol` Enabled |
| 2 | Enable plugin: All Toolsets | `.uproject` 에 `AllToolsets` Enabled |
| 3 | Enable plugin: Terminal | `.uproject` 에 `Terminal` Enabled |
| 4 | Auto Start Server | `EditorPerProjectUserSettings.ini` `[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]` `bAutoStartServer=True` |
| 5 | Terminal Startup Commands | 같은 ini `[/Script/Terminal.TerminalSettings]` 에 `set TERM=xterm-256color` · `cd /d "<프로젝트 폴더>"` · `claude` (빠진 것만 뒤에 추가) |
| 6 | Generate Claude Code client config | 콘솔 `ModelContextProtocol.GenerateClientConfig ClaudeCode` → `<프로젝트>/.mcp.json` |

- ini 는 `<프로젝트>/Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini` (Editor Preferences 가 저장되는 곳).
- `.uproject` 를 고치기 전에 `<이름>.uproject.bak` 으로 백업한다.
- Epic 문서는 Auto Start Server 가 기본으로 켜져 있다고 하지만 **5.8.4 소스의 기본값은 `false`** 라서 명시적으로 켠다.
- `claude` 명령이 PATH 에 있어야 Terminal 에서 실행된다 (툴 범위 밖).
- 알려진 엔진 문제: MCP 서버를 켠 에디터가 떠 있는 채로 쿡하면 같은 포트를 두 번 열어 쿡이 실패할 수 있다.

---

## 3. 프로파일 작성 규칙 (Claude 가 프로파일을 만들거나 고칠 때)

프로파일 = `profiles/<id>.json` 하나. 파일 이름(`<id>`)은 소문자 + 밑줄. 툴을 다시 열면 목록에 나타난다 (재시작 불필요).

```json
{
  "name": "Claude MCP",
  "description": "One or two English sentences shown under the combo box.",
  "min_engine": "5.8",
  "max_engine": "5.9",
  "steps": [ { "type": "...", "label": "...", ... } ]
}
```

- `name` · `description` · `label` 은 **UI 에 나가는 문자열 → 영어** (전역 규칙 6장).
- `min_engine` / `max_engine` 은 선택. `"5.8"` = 5.8.0 이상 (5.8.x 전부 포함). 없으면 모든 버전.
  **5.8 전용 플러그인 · 설정을 쓰면 반드시 `min_engine` 을 적는다** — 없는 플러그인을 `.uproject` 에 켜면 프로젝트가 안 열린다.
- 문자열 안의 자리표시자: `{project_dir}` (끝 `\` 없는 절대 경로) · `{project_file}` · `{project_name}` · `{engine_dir}`.

### 3.1 단계 종류

| type | 필수 키 | 하는 일 | 언제 |
|------|---------|---------|------|
| `enable_plugin` | `plugin` (`.uplugin` 파일 이름) | `.uproject` 의 `Plugins` 에 Enabled 로 넣는다 | 에디터가 꺼진 뒤 |
| `ini_value` | `ini` · `section` · `key` · `value` | `Saved/Config/<플랫폼>Editor/<ini>.ini` 의 그 키를 값 하나로 | 에디터가 꺼진 뒤 |
| `ini_array_add` | `ini` · `section` · `key` · `values` | 배열에 **빠진 값만** 뒤에 추가 (지금 값 유지, 중복 없음) | 에디터가 꺼진 뒤 |
| `console_command` | `command` (선택 `check_file` · `requires_plugins`) | 콘솔 명령 실행. `check_file` 이 있으면 그 파일로 완료 판정 | 플러그인이 로드돼 있으면 즉시, 아니면 재시작 뒤 |

- 모든 단계에 `label` 을 단다 (목록에 보이는 이름).
- **설정 값 찾는 법**: 설정 클래스 헤더에서 `UCLASS(config=<ini>)` 와 `UPROPERTY(Config)` 이름을 본다.
  `section` = `/Script/<모듈>.<클래스 이름에서 U 뺀 것>`, `key` = **C++ 프로퍼티 이름 그대로** (`bAutoStartServer`, snake_case 아님).
  `config=EditorPerProjectUserSettings` 면 `ini` 도 `EditorPerProjectUserSettings`.
- 완료 판정은 그 섹션의 CDO(`/Script/<모듈>.Default__<클래스>`)를 읽어서 한다 → 클래스가 로드돼 있어야 정확하다.
- bool 값은 `"True"` / `"False"` 로 쓴다.

### 3.2 새 단계 종류가 필요할 때

위 4 종류로 모자라면 `core.py` 의 `evaluate()` 에 `_eval_<type>` 을, 파일 수정이면 `files.py` 의
`apply_edits()` 에 edit 종류를 더하고, `profiles.STEP_TYPES` · `REQUIRED_KEYS` 와 이 표를 갱신한다.
**에디터가 켜진 동안 ini 를 직접 고치는 단계는 만들지 않는다** (4절).

### 3.3 확인

프로파일을 만들거나 고친 뒤 `Docs/verify/verify_a00540_setup.py` 를 그 프로파일이 지원하는 엔진에서 돌린다.
`profiles load` 가 PASS 여야 형식이 맞는 것이다.

---

## 4. 왜 이렇게 만들었나 (실측 2026-12-13, UE 5.8.4)

- **MCP · Terminal 설정 클래스는 파이썬 클래스가 없다.** `unreal.ModelContextProtocolSettings` 가 `None`.
  CDO 를 `find_object` 로 잡으면 C++ 이름으로 읽고 쓸 수는 있지만 `save_config` 가 없어서 **세션 한정**이다.
- 5.8 의 `ConfigSettingsToolset.SetSectionProperties`(`call_method` 로 호출 가능)는 저장까지 하지만,
  설정 섹션이 **Editor Preferences 창을 한 번 열어야 등록**된다 (`FSettingsEditorModule::CreateEditor` → `UpdateSettings(true)`).
  커맨드렛에서는 MCP · Terminal 섹션이 아예 없었다. 그래서 쓰지 않는다.
- 켜진 에디터의 `EditorPerProjectUserSettings.ini` 를 직접 고치면, 에디터가 종료할 때 메모리에 든 설정으로 파일을 다시 써서
  지워질 수 있다. → **에디터가 꺼진 뒤 도우미 프로세스(`helper.py`, 엔진 `python.exe`)가 파일을 고친다.**
  플러그인도 어차피 재시작해야 로드되므로 한 번의 재시작에 같이 처리한다.
- ini 배열은 **접두어 없는 줄을 여러 번** 쓴다. `+StartupCommands=` 로 쓰면 Saved 층에서 빈 배열로 읽혔다.
- 파이썬에는 에디터 재시작 API 가 없다 (`quit_editor` 뿐). → 도우미가 끝나기를 기다렸다가 `UnrealEditor.exe <uproject>` 로 다시 띄운다.
  처음 띄울 때 준 명령줄 인자(`-PLUGIN=` 등)는 이어지지 않는다.

### 4.1 파일

| 파일 | 내용 |
|------|------|
| `Saved/JUNTools/setup_job.json` | 도우미가 할 일 (Apply 가 쓰고, 도우미가 끝나면 지운다) |
| `Saved/JUNTools/setup_helper.log` | 도우미 기록 (누적) |
| `Saved/JUNTools/setup_result.json` | 도우미 결과 → 다음 시작 때 로그에 요약하고 지운다 |
| `Saved/JUNTools/setup_pending.json` | 재시작 뒤 실행할 콘솔 명령. 필요한 플러그인이 끝내 안 뜨면 3 번 시작 뒤 포기 |

### 4.2 모듈

| 모듈 | 역할 | `unreal` |
|------|------|----------|
| `profiles.py` | 프로파일 읽기 · 형식 검사 · 삭제 · 버전 비교 · 자리표시자 | 안 씀 |
| `files.py` | `.uproject` · ini 편집 (인코딩 · 줄바꿈 보존, 백업) | 안 씀 |
| `helper.py` | 도우미 프로세스 (에디터 종료 대기 → `files.apply_edits` → 재실행) | 안 씀 |
| `core.py` | 단계 검사 · 계획 · 도우미 실행 · 콘솔 명령 | 씀 |
| `pending.py` | 시작 때 결과 요약 · 재시작 뒤 명령 실행 (`init_unreal.py` 가 부른다) | 씀 |
| `ui.py` | EUW 탭 조립 · 확인 창. EUW 를 못 띄우면 확인 창만으로 동작 | 씀 |

---

## 5. 5.8 미만 호환

- `JUNTools.uplugin` 에 MCP · Terminal · AllToolsets 를 **넣지 않는다.** 넣으면 그 플러그인이 없는 5.4 ~ 5.7 에서 JUNTools 전체가 로드에 실패한다.
- 5.8 전용 이름은 실행 중에만 문자열로 찾는다 (`find_object`, `.uproject` 편집). 모듈 임포트는 5.4 에서도 성공한다.
- 툴은 모든 버전에서 열리고, 범위 밖 프로파일만 Apply 가 꺼진다.

---

## 6. 검증

`Docs/verify/verify_a00540_setup.py` — 단계(`JUN_A00540_STAGE`)별로 돌린다.

| 단계 | 엔진 | 결과 (2026-12-13) |
|------|------|------------------|
| `basic` — 프로파일 · 버전 · 파일 편집(UTF-16 · 한글 · CRLF) · 도우미 · UI 조립 · pending · 버전 차단 | 5.4.4 · 5.5.4 · 5.7.4 | **31/31** |
| 〃 (버전 차단 2 개 제외) | 5.8.4 | **29/29** |
| `apply` — 플러그인이 꺼진 새 프로젝트에서 Apply(When I close) → 커맨드렛 종료 뒤 도우미가 5 개 파일 수정 | 5.8.4 | **4/4** + 도우미 로그 5/5 OK |
| `after` — 다음 시작 때 결과 요약 · `.mcp.json` 생성 · 6 단계 모두 Done · 다시 Apply = nothing | 5.8.4 | **6/6** |
| 회귀: `verify_menu.py` · `verify_a00530_renamer.py` | 5.4.4 · 5.8.4 | 5/5 · 91/91 |

헤드리스로 확인할 수 없는 것: 탭 모양, Restart Now 로 실제 재시작, Terminal 패널에서 `claude` 실행, Claude Code 가 MCP 서버에 붙는지.
→ `Project_JUN`(5.8) 에서 에디터로 확인한다 (계획서 §6.2).
