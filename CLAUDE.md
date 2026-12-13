# HRA report auto-formatter (hra_text)

Fixes HRA 20th-cohort reports (경영서, 기업실무, 고전) in hwp/hwpx/docx to the template (`hra-fix`) and leaves memos in a fixed style describing each fix.
Also: merged volume `hra-merge`, mail-attachment auto-fix `hra-mail`, new-report writer `hra-write`, Windows exe.

## Task → doc

| Task | Read |
|---|---|
| Add/change formatting rules (the single source of truth) | `docs/FORMAT_RULES.md` |
| Write a new report — never edit hwpx XML directly: draft .md → `hra-write` → `hra-fix fix` | `docs/WRITE.md` |
| Architecture, pass order, merge, release/mail structure, past decisions | `docs/DESIGN.md` (relevant section only) |
| End-user guide (exe, window, mail) | `docs/사용법.md` |

## Always

- Rule change order: **FORMAT_RULES.md → code → tests → one commit**. Each rule implementation carries its `RULE_ID` (`R01`…) and its memo text
  must match the FORMAT_RULES template (`tests/test_rules_sync.py` checks both). Update the status and change-history tables too.
  When a user answer resolves a Q item, put it into the rule and remove it from Q.
- **Commit without asking** [U] 2026-11-04 — after tests pass. Docs change on `main` and merge into each branch; code goes on `hwpx-xml`.
  Push `hwpx-xml` only when a release build is needed (a push triggers the Windows build).
- Branches: `main` shared docs · `hwpx-xml` primary dev (WSL, edits hwpx XML) · `hwp-com` secondary (Windows Hangul COM). Both follow the same FORMAT_RULES.
- **Public repo** (Rhombusbork/hra_text): never commit real hwp/hwpx (student names). Tests use pseudonymized synthetic fixtures (`tests/fixtures/`).
  The cover template (reference volume) is not included either.
- Never overwrite input files. Outputs: `_피드백.hwpx` (memos) + `_수정본.hwpx` (no memos) + `_변경내역.txt`.

## Dev commands

```bash
.venv/bin/pytest
.venv/bin/hra-fix convert|dump|fix|compare …     # fix: <file|dir> [-o output] [--rules R01,R03] [--no-memo]
.venv/bin/hra-merge <files…> --cover <reference volume> [--date …] | --list <volume> | <files…> --insert <volume> [--at N]
.venv/bin/hra-write <template.hwpx> <draft.md> -o out/<name>.hwpx
.venv/bin/hra-mail setup|check|watch            # first time: venv + requirements.txt, scripts/build_hwp2hwpx.sh (Java)
```
