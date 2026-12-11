---
title: 작업 일지 (WORKLOG) — Unreal
aliases: [WORKLOG, 작업일지, devlog, UE 작업일지]
tags: [worklog, unreal, unreal-python]
updated: 2026-12-11
---

# 작업 일지 (WORKLOG) — Unreal

git 커밋 기록을 근거로 하루 작업을 요약한다. 최신 날짜가 위.
마야 쪽 일지는 `Maya_Python/JUN_All/docs/WORKLOG.md` 에 따로 있다.

**이 파일은 현재 월을 담는다.** 지난 달은 [`worklog/`](worklog/) 로 내려간다 —
파일 자체는 늘 이 경로에 있으므로 이 문서를 가리키는 링크는 깨지지 않는다.
트리거와 절차는 [`worklog/README.md`](worklog/README.md).

> [!info] 보기
> Obsidian 에서 `JUN_UE/Docs` 를 vault(또는 폴더)로 열면 속성/태그/링크가 동작한다.
> 굵게/링크가 별표째 보이면 소스 모드이므로 `Ctrl+E` 로 읽기/라이브 프리뷰 전환.

---

## 지난 달 보관

| 월 | 파일 | 작업일 |
|----|------|--------|
| 2026-11 | [`worklog/2026-11.md`](worklog/2026-11.md) | 1일 |
| 2026-09 | [`worklog/2026-09.md`](worklog/2026-09.md) | 1일 |
| 2026-08 | [`worklog/2026-08.md`](worklog/2026-08.md) | 2일 |

---

## 2026-12-11 (오늘)

> [!summary] **`A00530_jun_renamer` v01.11 — Default 모드에 n 번째 자리 문자열 삽입 (Insert)** (플러그인 v01.15→01.16) `#A00530` `#rename`
- 요청: JUN_Renamer 의 Default 모드에서 n 번째 자리에 원하는 문자열을 삽입하는 기능. **이미 있으면 만들지 말 것.**
- 확인: `naming.py` · `ui.py` · `ui_tab.py` 를 훑어 기존 연산이 Trim · Search/Replace · Prefix · Suffix · 네이밍 규칙 · 텍스트 정리뿐임을 확인 → 위치 지정 삽입은 없어서 새로 만들었다.
- 한 일: 순수 로직 `naming.insert_at(name, text, index, from_end)` — `index` = 앞에 남길 글자 수(0 = 맨 앞), `from_end` 면 뒤에서 셈(0 = 맨 끝), 범위를 넘으면 끝에 붙임.
  `RenameOptions` 에 `insert_text` · `insert_index` · `insert_from_end`, 계산 순서 Trim → Search/Replace → **Insert** → Prefix → Suffix (Prefix 를 붙여도 자리가 밀리지 않게).
  `Insert Text` 가 있으면 수동 입력으로 쳐서 Naming Convention 은 쓰지 않는다. 설정 패널 Rename 섹션에 `Insert Text` · `Insert At` · `Insert From End` (UI 문자열 영어).
  설정 클래스 구성이 바뀌어 `CLASS_LAYOUT` 3 → 4 — **에디터 재시작 필요**.
- 문서: [A00530_JUNRenamer](Tools/A00530_JUNRenamer.md) 3.3절 신설(Copy Name 은 3.4 로), `CHANGELOG.md` v01.16.
- 검증: `verify_a00530_renamer.py` 에 Insert 3개(2번째 자리 · 뒤에서 0 · 범위 초과) 추가 → 새 스크래치 프로젝트에서 UE 5.4.4 · 5.7.4 **91/91**.
  5.4 의 `MTAccessDetector` ensure 1건은 변경 전부터 나던 엔진 쪽 경고. 패널 모양은 에디터 확인 대기.
- 커밋 · 푸시: `88ce301` → `origin/main` (푸시 요청 턴에). 작업 트리의 `.obsidian/` · `.ref/` 는 이 세션 것이 아니라 그대로 둠.

> [!summary] **WORKLOG 월 롤링 도입** — Maya_Python 규칙 적용 `#worklog`
- 요청: 워크로그 문서를 만들고 요청 사항 · 작업 사항을 정리. 생성 규칙은 `Maya_Python` 을 따를 것.
- 한 일: 마야 규칙(`JUN_All/docs/worklog/README.md`)대로 루트 `Docs/WORKLOG.md` 는 **현재 월**만 담고, 지난 달은 [`worklog/`](worklog/) 로 **순수 이동** — 2026-08 · 2026-09 · 2026-11.
  루트 경로는 그대로 둠. 보관본의 상대 링크 2건에 `../` 를 붙임. 오늘 항목을 마야 포맷(요청 · 한 일 · 검증 · 태그)으로 다시 씀.

> [!summary] `A00530_jun_renamer` **목록 칸 겹침 수정** (플러그인 v01.14→01.15, 툴 v01.10)
- 요청: Default 모드에서 `MaterialInstanceConstant` 같은 긴 타입 이름이 Current Name 칸과 겹침. 드래그로 칸 폭 조절 또는 더 나은 방법.
- UMG 에 `Splitter` 가 없음을 5.4 · 5.7 에서 확인(드래그 열은 C++ 필요) → **Type 열 자동 맞춤**(숨긴 글자 Overlay, `umg.fit_width`)
  + 이름 · 상태 칸 말줄임(`umg.text(clip=True)`) + 행 툴팁에 전체 이름.
- 검증 5.4.4 · 5.7.4 **88/88**. 화면 폭은 에디터 확인 대기. #A00530 #widgets
