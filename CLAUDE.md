# HRA 보고서 자동 서식 교정 프로그램 (hra_text)

HRA 20기 보고서(경영서·기업실무·고전) hwp/hwpx/docx 를 양식대로 고치고(`hra-fix`), 고친 내용을 정해진 문체의 메모로 남긴다.
합본 `hra-merge`, 메일 첨부 자동 교정 `hra-mail`, 새 보고서 쓰기 `hra-write`, 윈도우 exe 도 있다.

## 이 작업 → 이 문서

| 작업 | 읽을 것 |
|---|---|
| 서식 규칙 추가·변경 (유일한 기준) | `docs/FORMAT_RULES.md` |
| 보고서 새로 쓰기 — hwpx XML 을 직접 다루지 말고 원고 .md → `hra-write` → `hra-fix fix` | `docs/WRITE.md` |
| 구조·패스 순서·합본·배포·메일 구조, 지난 결정 | `docs/DESIGN.md` (해당 절만) |
| 사용자용 사용법 (exe·창·메일) | `docs/사용법.md` |

## 매번 지킬 것

- 규칙 변경 순서: **FORMAT_RULES.md → 코드 → 테스트 → 한 커밋**. 규칙 구현은 `RULE_ID`(`R01`…)를 갖고, 메모 문구는 FORMAT_RULES 템플릿과 같아야 한다
  (`tests/test_rules_sync.py` 가 검사). 구현 상태·변경 이력 표도 함께 갱신. 사용자 답으로 Q 가 풀리면 규칙에 넣고 Q 에서 지운다.
- **커밋은 묻지 않고 바로 한다** [U] 2026-11-04 — 테스트 통과 뒤. 문서는 `main` 에서 고쳐 각 브랜치로 병합, 코드는 `hwpx-xml`.
  배포판 빌드가 필요할 때만 `hwpx-xml` 을 push (push 하면 윈도우 빌드가 돈다).
- 브랜치: `main` 공통 문서 · `hwpx-xml` 1차 개발(WSL, hwpx XML 직접 수정) · `hwp-com` 2차(Windows 한글 COM). 둘 다 같은 FORMAT_RULES 를 따른다.
- **공개 저장소**(Rhombusbork/hra_text): 실제 hwp/hwpx 는 커밋하지 않는다(학생 이름). 테스트는 가명 합성 fixture(`tests/fixtures/`).
  표지 양식(참고 합본)도 넣지 않는다.
- 입력 파일은 절대 덮어쓰지 않는다. 결과는 `_피드백.hwpx`(메모) + `_수정본.hwpx`(메모 없음) + `_변경내역.txt`.

## 개발 명령

```bash
.venv/bin/pytest
.venv/bin/hra-fix convert|dump|fix|compare …     # fix: <파일|폴더> [-o output] [--rules R01,R03] [--no-memo]
.venv/bin/hra-merge <파일…> --cover <참고 합본> [--date …] | --list <합본> | <파일…> --insert <합본> [--at N]
.venv/bin/hra-write <틀.hwpx> <원고.md> -o out/<이름>.hwpx
.venv/bin/hra-mail setup|check|watch            # 처음: venv + requirements.txt, scripts/build_hwp2hwpx.sh (Java)
```
