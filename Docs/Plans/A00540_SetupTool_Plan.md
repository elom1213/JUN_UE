# A00540 — Setup Tool · 작업 계획서

> 언리얼에 하고 싶은 세팅 묶음(A 세팅, B 세팅 …)을 **Profile** 로 정의해 두고,
> **버튼 하나로** 그 세팅을 전부 적용하는 에디터 툴.
> 첫 프로파일은 UE 5.8+ 에서 Claude Code 를 MCP 로 붙이는 **`Claude MCP`**.

- **작성일**: 2026-12-13
- **작성자**: Ji Hun Park (Junny)
- **대상 저장소**: `JUN_UE` (플러그인 `JUNTools`, 현재 v01.17)
- **툴 번호**: `A00540_setup_tool` (A00530 다음)
- **상태**: **구현 완료 (2026-12-13)** — P0 ~ P6 완료. **P7(`Project_JUN` 에디터 확인) 남음**
  → 툴 문서: [../Tools/A00540_SetupTool.md](../Tools/A00540_SetupTool.md) · 검증: [../verify/verify_a00540_setup.py](../verify/verify_a00540_setup.py)
- **결정 (2026-12-13)**: UI = 도킹 탭(A00530 EUW 를 사용자가 5.4 에서 복제 → `EUW_SetupTool`, 탭 제목 `JUN Setup Tool`) ·
  삭제 = 파일 삭제 · 재시작 뒤 = 다음 부팅 때 자동 · 프로파일 = 툴 폴더 `profiles/`
- **선행 문서**: [00_UE_Tool_Plugin_Guide.md](../00_UE_Tool_Plugin_Guide.md)
- **테스트 프로젝트**: `H:\235_JUN_UE_Project\Project_JUN` (UE 5.8, `Plugins/JUN` → 이 저장소 심볼릭 링크) — 사용자 지정

---

## ★ 구현 결과 — 계획과 달라진 점 (P0 실측 반영)

P0(5.8.4 헤드리스)에서 **설정을 파이썬으로 저장할 길이 없다**는 게 확인돼 §3.3 · §3.4 의 설계를 바꿨다.

| 계획 | 실측 | 바뀐 설계 |
|------|------|-----------|
| 설정 CDO + `save_config` | MCP · Terminal 설정 클래스는 파이썬 클래스가 없다 → CDO 는 잡히지만 `save_config` 없음(세션 한정) | 쓰지 않음 |
| (대안) 5.8 `ConfigSettingsToolset.SetSectionProperties` | `call_method` 로 호출은 되지만 섹션이 **Editor Preferences 창을 연 뒤에야** 등록된다 | 쓰지 않음 |
| 재시작 전 단계 / 후 단계 | 켜진 에디터의 ini 를 고치면 종료 때 덮어쓸 수 있다 | **파일 단계(플러그인 · ini)는 전부 에디터가 꺼진 뒤 도우미 프로세스(`helper.py`, 엔진 python.exe)가 처리**, 콘솔 단계만 재시작 뒤 |
| `Restart Now` = 재시작 API | 파이썬에는 `quit_editor` 뿐 | 도우미가 종료를 기다렸다가 파일을 고치고 `UnrealEditor.exe <uproject>` 로 다시 띄운다. No = 사용자가 닫을 때 적용 |
| step 종류 `set_setting` / `append_setting` | ini 배열은 **접두어 없는 줄 반복**이어야 읽힌다(`+Key=` 는 Saved 층에서 빈 배열) | `ini_value` / `ini_array_add` |

검증 결과는 툴 문서 §6 — 5.4 · 5.5 · 5.7 31/31, 5.8 29/29 + 끝에서 끝(apply 4/4 → after 6/6), 기존 툴 회귀 없음.
아래 본문은 계획 당시 기록으로 남긴다.

---

## 0. 요약

| 항목 | 결론 |
|------|------|
| 무엇을 만드는가 | 프로파일 목록에서 하나 고르고 `Apply` 를 누르면 그 프로파일의 단계(step)를 차례로 적용하는 툴 |
| 프로파일은 무엇인가 | **데이터 파일(JSON) 하나 = 프로파일 하나.** 코드가 아니라 "어떤 단계를 어떤 값으로" 만 적는다 |
| 생성 · 수정 | **Claude 가 JSON 을 쓴다.** 새 종류의 단계가 필요할 때만 파이썬 액션을 추가한다 (§3.3) |
| 삭제 | **사용자가 툴 UI 의 `Delete Profile` 버튼**으로 한다 (확인 창) |
| 첫 프로파일 | `Claude MCP` — 플러그인 3개 활성화 · Auto Start Server · Terminal Startup Commands 3줄 · `ModelContextProtocol.GenerateClientConfig ClaudeCode` |
| 5.8 미만 호환 | **툴 자체는 5.4+ 에서 열린다.** 프로파일마다 `min_engine` 을 두고, 미달이면 회색 처리 + 이유 표시. `.uplugin` 에 5.8 전용 의존성을 **넣지 않는다** (§4) |
| 재시작 문제 | 플러그인 활성화는 재시작이 있어야 적용된다 → **재시작 전 단계 / 재시작 후 단계**로 나누고, 후반부는 다음 부팅 때 `init_unreal.py` 가 자동 이어서 실행 (§3.4) |
| 핵심 원칙 | **멱등**(두 번 눌러도 결과 같음) · **Check 먼저**(무엇이 바뀔지 보여 줌) · **백업**(`.uproject` 수정 전 사본) |

---

## 1. 요구 사항 (사용자 원문 정리)

1. 세팅 묶음을 **Profile** 로 분류한다.
2. 프로파일은 **Claude 로 생성 · 수정**, **사용자가 삭제**할 수 있다.
3. 첫 프로파일 **`Claude MCP`** (UE 5.8 이상):
   - 플러그인 **Unreal MCP**, **All Toolsets**, **Terminal** 활성화
   - Editor Preferences → **Auto Start Server** 체크
   - Editor Preferences → **Startup Commands** 에 3줄 추가
     1. `set TERM=xterm-256color`
     2. `cd /d "{해당 프로젝트 경로}"`
     3. `claude`
   - 콘솔에 `ModelContextProtocol.GenerateClientConfig ClaudeCode` 실행
4. 손으로 하던 위 과정을 **버튼 하나**로.
5. **기존 툴(A00500 ~ A00530)은 5.8 미만에서도 계속 동작**해야 한다.

---

## 2. 확인된 사실 · 아직 모르는 것

### 2.1 확인된 것

| 사실 | 근거 |
|------|------|
| 이 PC 의 엔진: **5.4 / 5.5 / 5.7 / 5.8** (`H:\001_Program\UE_5.x`) | `LauncherInstalled.dat` |
| 플러그인 식별자: Unreal MCP = **`ModelContextProtocol`** · All Toolsets = **`AllToolsets`** · Terminal = **`Terminal`**. 셋 다 `Engine/Plugins/Experimental/` 아래, `EnabledByDefault: false` | 5.8 `.uplugin` 의 `FriendlyName` |
| Auto Start Server = `UModelContextProtocolSettings::bAutoStartServer` (`bool`, **소스 기본값 `false`**) · `config=EditorPerProjectUserSettings` → ini 섹션 `[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]` | 5.8 `ModelContextProtocolSettings.h` |
| Startup Commands = `UTerminalSettings::StartupCommands` (**`TArray<FString>`**) · `config=EditorPerProjectUserSettings` → `[/Script/Terminal.TerminalSettings]` | 5.8 `TerminalSettings.h` |
| `ModelContextProtocol.GenerateClientConfig <ClaudeCode\|Cursor\|VSCode\|Gemini\|Codex\|All>` 는 `ModelContextProtocolEngine` 모듈의 콘솔 명령. ClaudeCode 는 **`.mcp.json`** (`mcpServers` 키)을 쓰고, 설치형 엔진이면 위치는 **`FPaths::ProjectDir()`** = 프로젝트 루트 | `ModelContextProtocolEngineModule.cpp` · `ModelContextProtocolClientConfig.cpp` |
| 테스트 프로젝트 `Project_JUN` 현재 상태: `.uproject` 에 세 플러그인 **이미 Enabled** · ini 에 `bAutoStartServer` / `StartupCommands` **없음** · `.mcp.json` **없음** → "재시작 없이 끝나는 경로" 를 먼저 시험할 수 있다. "재시작 경로" 는 `.uproject` 복사본(플러그인 끈 것)으로 | 2026-12-13 파일 확인 |
| MCP 서버 기본 주소 `http://127.0.0.1:8000/mcp`. Epic 문서는 Auto Start 가 기본 켜짐이라 하지만 **5.8 소스 기본값은 `false`** → 소스를 믿고 툴이 명시적으로 켠다 | Epic 문서 *Unreal MCP in Unreal Editor* · 소스 |
| 수동 시작 콘솔 명령 `ModelContextProtocol.StartServer [port]`. 커맨드렛에서는 자동 시작 안 함, `-ModelContextProtocolStartServer` 인자로 강제 가능 | Epic 문서 |
| 클라이언트 설정 생성은 UI 버튼(`Generate Client Config`, 기본 Claude Code)으로도 있다 | Epic 문서 |
| 알려진 문제: 에디터가 켜진 채 쿡을 돌리면 **같은 포트로 서버를 또 띄워 쿡 실패** | UE 포럼 버그 리포트 |
| 이 저장소의 툴은 5.4 · 5.5 · 5.7 헤드리스 검증 체계가 이미 있다 | `Docs/verify/*.py`, 메모리 `unreal-python-tool-verify` |

### 2.2 Phase 0 에서 5.8 헤드리스로 실측할 것 (이름은 확인됐고, **파이썬에서 닿는지** 가 남았다)

| 미확인 | 왜 중요한가 |
|--------|-------------|
| `unreal.ModelContextProtocolSettings` · `unreal.TerminalSettings` 가 파이썬 클래스로 보이는지, 아니면 CDO(`find_object(None, "/Script/Terminal.Default__TerminalSettings")`)로만 잡히는지 · `save_config` 유무 | CLAUDE.md §3 함정: 파이썬 클래스가 없으면 값 설정이 **세션 한정**이 된다 |
| `TArray<FString>` 를 파이썬에서 읽고 덧붙여 다시 넣을 수 있는지 (`get_editor_property` / `set_editor_property`) | Startup Commands 멱등 추가 |
| 플러그인 활성 여부를 읽는 파이썬 API 유무 | 없으면 `.uproject` 를 직접 읽는다 (어차피 쓰기는 `.uproject` 직접) |
| `execute_console_command(None, "ModelContextProtocol.GenerateClientConfig ClaudeCode")` 가 커맨드렛에서도 `.mcp.json` 을 쓰는지 | 헤드리스로 마지막 단계까지 증명 가능한지 |
| 에디터 재시작을 파이썬에서 요청하는 API 유무 | `Restart Now` 버튼을 넣을지, 안내만 할지 |
| 5.8 에서 메뉴 · EUW · 기존 4 툴이 그대로 뜨는지 | 회귀 확인 |

> 이 실측은 `Project_JUN` 이 아니라 **스크래치 프로젝트**(빈 `.uproject` + `Plugins/` 정크션)에서 한다.
> `Project_JUN` 은 P7 실사용 확인용으로 아낀다 — 헤드리스가 그 프로젝트의 `Saved/` · DDC 를 건드리지 않게.

---

## 3. 설계

### 3.1 구조

```
Content/Python/jun_tools/tools/A00540_setup_tool/
├── core.py            프로파일 로드 · 검사(Check) · 적용(Apply) · 이어서 실행(Resume)
├── actions.py         단계 종류별 구현 (enable_plugin / set_setting / append_setting / console_command …)
├── engine.py          엔진 버전 판별 · 버전 비교 (5.4 호환 코드만)
├── pending.py         재시작 후 이어갈 단계 기록 · 부팅 시 처리 (A00530 leftovers.py 와 같은 자리)
├── ui.py              EUW 탭 (A00530 ui_tab.py 패턴) + 실패 시 모달 대체
└── profiles/
    └── claude_mcp.json
```

### 3.2 프로파일 파일 형식 (이름은 5.8 소스로 확인됨, 형식은 초안)

```json
{
  "name": "Claude MCP",
  "description": "Use Claude Code with the Unreal MCP server (UE 5.8+).",
  "min_engine": "5.8",
  "steps": [
    { "type": "enable_plugin", "plugin": "ModelContextProtocol",  "label": "Enable Unreal MCP" },
    { "type": "enable_plugin", "plugin": "AllToolsets",           "label": "Enable All Toolsets" },
    { "type": "enable_plugin", "plugin": "Terminal",              "label": "Enable Terminal" },
    { "type": "set_setting",
      "class": "/Script/ModelContextProtocolEngine.ModelContextProtocolSettings",
      "property": "bAutoStartServer", "value": true,
      "label": "Auto Start Server" },
    { "type": "append_setting",
      "class": "/Script/Terminal.TerminalSettings", "property": "StartupCommands",
      "values": ["set TERM=xterm-256color", "cd /d \"{project_dir}\"", "claude"],
      "label": "Terminal startup commands" },
    { "type": "console_command",
      "command": "ModelContextProtocol.GenerateClientConfig ClaudeCode",
      "after_restart": true,
      "check_file": "{project_dir}/.mcp.json",
      "label": "Generate Claude Code client config" }
  ]
}
```

- **`{project_dir}`** 같은 자리표시자는 적용 시점에 치환한다. `{project_dir}` = `unreal.Paths.project_dir()` 를
  절대 경로 + 윈도우 구분자(`\`)로 바꾸고 끝의 `\` 를 뗀 것. `{project_file}` · `{engine_dir}` 도 함께 지원.
- 프로파일은 **선언형**이라 Claude 가 새로 만들 때 파이썬을 건드릴 일이 거의 없다.
- `min_engine` 미달 프로파일은 목록에 남기되 비활성 + `Requires UE 5.8+ (current: 5.7.4)` 표시.

### 3.3 단계(step) 종류 — `actions.py`

각 액션은 같은 모양의 두 함수를 가진다. **`check()` 는 아무것도 바꾸지 않는다.**

| type | check() | apply() | 재시작 필요 |
|------|---------|---------|-------------|
| `enable_plugin` | 이미 켜져 있나 (`.uproject` 의 `Plugins` 목록, 또는 Phase 0 에서 찾은 API) | `.uproject` JSON 에 `{"Name":…, "Enabled":true}` 추가/수정. **수정 전 `.uproject.bak` 백업** | **예** |
| `set_setting` | 현재 값 == 목표 값 | 설정 CDO 에 값 설정 + `save_config`. 클래스가 아직 로드 안 됐으면(=플러그인을 방금 켰으면) **`after_restart` 로 미룬다** | 플러그인을 방금 켰으면 예 |
| `append_setting` | 목표 값이 전부 이미 들어 있나 | **빠진 것만** 순서대로 추가 (중복 금지 = 멱등) | 경우에 따라 |
| `console_command` | 정의된 경우 결과 파일 존재 여부 (예: `.mcp.json`) | `execute_console_command` | 앞 단계 플러그인이 로드돼 있어야 함 |

> **에디터가 켜진 채 `EditorPerProjectUserSettings.ini` 를 파일로 직접 고치지 않는다.** 에디터는 이 파일을
> 메모리에 들고 있다가 종료할 때 통째로 다시 쓰므로 직접 고친 내용이 지워질 수 있다. 설정은 항상 CDO + `save_config` 로.

새 종류가 필요해지면(예: 프로젝트 설정 ini 편집, 에디터 뷰포트 설정) **액션을 하나 추가**하고 이 표와
툴 문서 §프로파일 작성 규칙에 적는다. Claude 가 프로파일을 만들 때 보는 곳이 그 문서다.

### 3.4 재시작을 끼고 "버튼 하나" 로 만들기

플러그인은 켜도 **에디터를 재시작해야 로드**된다. 그 전에는 MCP · Terminal 설정 클래스도,
`ModelContextProtocol.*` 콘솔 명령도 없다. 그래서:

```
[Apply] 클릭
 ├─ 1) Check 로 할 일 목록 계산 → 확인 창 ("These 6 steps will be applied …")
 ├─ 2) 지금 할 수 있는 단계 실행 (enable_plugin, 이미 로드된 설정 클래스)
 ├─ 3) 남은 단계(after_restart · 클래스 미로드)를 pending 파일에 기록
 │      Saved/JUNTools/setup_pending.json  (프로파일 이름 + 남은 step id)
 └─ 4) "Restart the editor to finish setup." + [Restart Now] / [Later]
            │  (Restart Now = unreal.SystemLibrary 재시작 API 가 있으면 사용, 없으면 안내만 — Phase 0)
            ▼
[다음 부팅] init_unreal.py → pending.resume_on_startup()
 ├─ pending 파일이 없으면 아무것도 안 함 (A00530 leftovers 와 같은 방식, 툴 본체 임포트 안 함)
 ├─ 남은 단계 실행 → 성공한 것은 기록에서 지움
 └─ 결과를 Output Log 에 요약: "[JUNTools] Setup 'Claude MCP': 6/6 done."
```

- 이미 플러그인이 다 켜져 있으면 1 → 2 에서 끝까지 한 번에 간다 (재시작 없음). **`Project_JUN` 이 지금 이 경우다.**
- pending 처리가 실패해도 **에디터 부팅은 계속** (기존 `init_unreal.py` 의 try/except 구조 그대로).
- pending 파일은 프로젝트의 `Saved/` 에 둔다 → git 에 안 들어가고 프로젝트마다 따로다.

### 3.5 UI (EUW 탭)

```
┌ JUN Setup Tool ────────────────────────────────┐
│ Help                                           │  ← 공용 MenuBar
│ Profile: [Claude MCP            ▼]  UE 5.8+    │
│ Use Claude Code with the Unreal MCP server.    │
│ ─────────────────────────────────────────────  │
│  ✓ Enable Unreal MCP                           │
│  ✗ Enable All Toolsets          (needs restart)│
│  ✗ Terminal startup commands    (1 of 3 missing)│
│  … Generate Claude Code config   (after restart)│
│ ─────────────────────────────────────────────  │
│ [Check]   [Apply]                [Delete Profile]│
└────────────────────────────────────────────────┘
```

- `umg.py` · `MenuBar` 공용 헬퍼 사용, 버튼 참조는 리스트에 보관(GC 함정, CLAUDE.md §1).
- EUW 에셋 `Content/A00540_setup_tool/EUW_SetupTool` — 루트 `VerticalBox`(`Root`) 하나, **5.4 에서 저장** (사용자 작업).
- EUW 를 못 찾으면 모달 디테일 뷰(드롭다운 + Apply 버튼)로 대체 — A00530 과 같은 안전망.
- 모든 UI 문자열 영어 (전역 규칙 6장).

### 3.6 삭제

- `Delete Profile` → 확인 창 → `profiles/<file>.json` 삭제 → 목록 갱신.
- 이 파일은 git 추적 대상이라 실수로 지워도 `git checkout` 으로 되살릴 수 있다. (§8-2 에서 방식 결정)
- **삭제는 이미 적용된 세팅을 되돌리지 않는다** — 문서와 확인 창에 명시.

---

## 4. 5.8 미만 호환 — 기존 툴을 지키는 규칙

| 규칙 | 이유 |
|------|------|
| **`JUNTools.uplugin` 의 `Plugins` 에 MCP · Terminal · All Toolsets 를 넣지 않는다** | 넣으면 그 플러그인이 없는 5.4 ~ 5.7 에서 **JUNTools 자체가 로드 실패** → 모든 툴이 죽는다. 활성화는 툴이 실행 중에 **대상 프로젝트의 `.uproject`** 에만 쓴다 |
| 5.8 전용 이름(`unreal.ModelContextProtocolSettings` 등)은 **모듈 최상단에서 참조하지 않는다** | `getattr(unreal, …, None)` / `find_object` 로 실행 시점에만 조회 → 5.4 에서도 임포트 성공 |
| `init_unreal.py` 의 pending 처리는 **별도 try 블록** | 처리 중 예외가 메뉴 등록 · A00530 정리를 막지 않게 |
| 메뉴 항목은 모든 버전에서 보인다 | 툴은 열리고, 프로파일만 버전별로 활성/비활성. "왜 안 되는지" 를 사용자가 볼 수 있다 |
| 파이썬 문법 · API 는 5.4 기준 | 기존 검증 하한과 동일 |
| 회귀 검증: 5.4 · 5.5 · 5.7 에서 **기존 verify 스크립트 전부 + 새 스크립트** | §6 |

---

## 5. 작업 단계

| 단계 | 내용 | 완료 조건 |
|------|------|-----------|
| **P0** | **5.8 실측** — 스크래치 프로젝트(MCP · Terminal · AllToolsets 켠 `.uproject`) + `verify_a00540_probe.py` 로 §2.2 표 확인 | §2.2 가 모두 사실로 채워짐 → 이 문서 §2 갱신 |
| P1 | `engine.py` · 프로파일 로더 · `profiles/claude_mcp.json` (P0 결과 반영) | 5.4/5.7 에서 로드 · `min_engine` 판정 정확 |
| P2 | `actions.py` — 4 종 `check()` / `apply()`, `.uproject` 백업 · 멱등 | 두 번 Apply 해도 `.uproject` · ini 가 같음 |
| P3 | `pending.py` + `init_unreal.py` 훅 | 헤드리스: pending 파일 → 재실행 → 처리 · 기록 삭제 |
| P4 | `ui.py` EUW 탭 + 모달 대체, `registry.py` 한 줄 (섹션 `Setup`) | 헤드리스: 대체 경로로 정상 종료 |
| P5 | 검증 스크립트 `verify_a00540_setup.py` → **5.4 · 5.5 · 5.7 · 5.8** | 전부 통과 + 기존 verify 회귀 없음 |
| P6 | 문서(`Docs/Tools/A00540_SetupTool.md` — **프로파일 작성 규칙 포함**) · `CHANGELOG.md` · `WORKLOG.md` · 버전 · 메모리 · `CLAUDE.md` §1 갱신, **로컬 커밋** (푸시는 요청 시) | — |
| P7 | **사용자 확인** — `Project_JUN`(5.8) 에서 Apply → 재시작 → 에디터 Terminal 에서 `claude` 가 뜨고 MCP 툴이 보임 (§6.2) | 1 번 항목 통과 |

---

## 6. 검증

### 6.1 헤드리스

**스크래치 프로젝트만 쓴다** (사내 프로젝트 · 사용자 프로젝트 건드리지 않음). `.uproject` 는 테스트마다 복사본.

| 엔진 | 확인 |
|------|------|
| 5.4 · 5.5 · 5.7 | 툴 임포트 성공 · `Claude MCP` 가 `Requires UE 5.8+` 로 비활성 · Apply 가 아무것도 바꾸지 않음 · **기존 verify 스크립트 전부 통과** |
| 5.8 | Check 결과 · Apply 후 `.uproject` 에 세 플러그인 · 백업 생성 · ini 값 · Startup Commands 3줄(두 번 Apply 해도 3줄) · pending 기록 → 재실행 시 콘솔 명령 · 결과 파일 |

증명할 수 없는 것: 실제 재시작 흐름, Terminal 패널에서 `claude` 가 실행되는지, Claude Code 가 MCP 서버에 붙는지
(커맨드렛은 MCP 서버를 자동 시작하지 않는다) → 6.2.

### 6.2 에디터 체크리스트 (사용자, 5.8)

1. `Project_JUN` 에서 `Tools > JUN > Setup Tool` → `Claude MCP` → `Apply` → (재시작) → **Terminal 에서 `claude` 가 프로젝트 폴더에서 뜨고, MCP 툴이 목록에 보인다** ← 최우선
2. Editor Preferences 에 Auto Start Server 체크 · Startup Commands 3줄이 보인다
3. Apply 를 한 번 더 눌러도 Startup Commands 가 6줄이 되지 않는다
4. 5.7 프로젝트에서 툴을 열면 프로파일이 비활성 + 이유가 보이고, 다른 JUN 툴은 평소대로 동작한다
5. `Delete Profile` 확인 창 → 목록에서 사라짐

---

## 7. 위험과 대응

| 위험 | 대응 |
|------|------|
| 설정 프로퍼티가 파이썬에 노출되지 않음 | ini 를 파일로 고치는 건 에디터가 덮어쓸 수 있어 쓰지 않는다(§3.3). 그 단계만 "수동 안내" 로 표시하고 나머지는 자동. P0 결과에 따라 확정 |
| 5.8 MCP 가 Experimental 이라 5.8.x / 5.9 에서 이름이 바뀜 | 이름은 전부 프로파일 JSON 에 있음 → 코드 수정 없이 JSON 만 고친다. 필요하면 `min_engine` / `max_engine` 으로 프로파일을 나눈다 |
| `.uproject` 를 잘못 써서 프로젝트가 안 열림 | 쓰기 전 `.bak` 백업 · JSON 파싱 → 수정 → 다시 직렬화(문자열 치환 금지) · 들여쓰기는 탭 유지 |
| 에디터가 켜진 채 쿡하면 MCP 포트 충돌로 쿡 실패 (알려진 엔진 버그) | 툴 문서에 경고. 툴이 고칠 문제는 아님 |
| 프로젝트 경로에 공백 · 한글 | `cd /d "…"` 따옴표 유지. P0 에서 한글 경로 프로젝트로 한 번 확인 |
| `claude` 가 PATH 에 없음 | 툴 범위 밖. Check 에서 `shutil.which("claude")` 로 **경고만** 표시 |
| Epic 문서(기본 켜짐)와 소스(기본 `false`)가 다름 | 기본값에 기대지 않고 항상 명시적으로 `True` 를 쓴다. 이미 켜져 있으면 check() 가 건너뜀 |

---

## 8. 결정이 필요한 것

1. **UI 형태** — A. EUW 탭(추천: A00530 과 동일, 에셋 하나 5.4 에서 제작 필요) / B. 모달 디테일 뷰만(에셋 불필요, 빠름)
2. **삭제 방식** — A. 파일 삭제(추천: git 으로 복구 가능) / B. `profiles/_deleted/` 로 이동 / C. `"hidden": true` 표시만
3. **재시작 후 이어서 실행** — A. 다음 부팅 때 자동(추천, §3.4) / B. 재시작 후 사용자가 Apply 를 한 번 더 누름
4. **프로파일 저장 위치** — A. 툴 폴더 `profiles/`(추천: 플러그인과 함께 이동, git 추적) / B. 프로젝트별 `Saved/` (프로젝트마다 다른 프로파일)

---

## 9. 범위 밖

- 적용한 세팅 **되돌리기(Revert)** — 이번엔 백업(`.uproject.bak`)만. 필요하면 다음 버전에서 액션별 `revert()` 추가
- 프로파일 편집 UI — 생성 · 수정은 Claude 가 JSON 으로 한다 (요구 사항)
- Claude Code 설치 · 로그인 자동화
- 여러 프로젝트에 한 번에 적용
