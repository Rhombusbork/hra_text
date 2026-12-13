# Design and implementation record (hra_text)

Moved from CLAUDE.md (2026-12-13). Architecture, reasons for decisions, past plans. The rules themselves: FORMAT_RULES.md; usage: 사용법.md, WRITE.md.

---

## Sample analysis (fixes the user made by hand)

### A. 기업실무: `…재제출 (1).hwp` → `…근로시간제 ).hwp`
| Item | Before | After | Rule |
|---|---|---|---|
| Style | 본문 / MS바탕글 / 제목 1 mixed | all 바탕글 | R01 |
| ■ 기업실무 | 10pt regular | 12pt bold | R03 |
| Left margin | 15pt (all 본문-style paragraphs) | 0 | R05 |
| Level-1 (Ⅰ.) indent | 10pt | 0 | R05 |
| Cover-area indent | 10pt | 0 | R05 |
| Table text | 8.5pt | 10pt | R03 |
| Table paragraphs | left, 1pt before/after, 110% line spacing | justify, 0, 160% | R04 R06 |
| Cover info table (cell text) | right-aligned, MS바탕글 | center, 바탕글 | R04 R14 |
| Spacing | 직종별유연근무제제안, 경영학과4학년 | 직종별 유연근무제 제안, 경영학과 4학년 | R11 |
| Cover blank lines | — | title position adjusted | R14 |

### B. 경영서: `…가이드).hwpx` → `…가이드)_피드백.hwpx`
| Item | Fix | Rule |
|---|---|---|
| Indent 5pt (`1000`) → 10pt (`2000`) | auto-fix | R05 |
| Memo: treat picture as char | memo | R07 |
| Memo: too much spacing → one line only | memo | R09 (dropped: blank lines as received) |
| Memo: source 8pt | memo | R08 |
| Memo: remove 4pt space after; mixed left/justify → justify | memo | R06 R04 |
| Memo: level-2/3 titles run together, not 바탕글 (Alt T / Alt C hints) | memo | R09 (dropped) R01 |
| Memo: 10.5pt → 10pt | memo | R03 |

Violations still left in the feedback version (the program should catch them too): `MS바탕글` and `제목 1/2` styles, some 10.5pt body, a Calibri space before titles,
space-faked indents, 3 objects with `treatAsChar="0"` (2 book-intro tables, 1 picture), indent 0 in chapters 6~9.

### C. Templates (경영서/기업실무/고전)
Template paragraphs spell out their formatting in text → basis of FORMAT_RULES R03~R08. The 고전 template has two parts, "발표자용" and "함께읽기용".

---

## Processing approach: "classify roles → one pass per rule"

Considered:
1. **Per paragraph**: check and fix every format per paragraph. Intuitive, but rules tangle in one function, hard to map 1:1 to the doc, hard to group identical memos.
2. **Per property pass**: all 바탕글 → all fonts → all sizes … 1:1 with rules and easy to maintain, but "what size should it be" depends on title vs body, so **each pass re-derives roles**.
3. **Chosen: step 1 role classification + step 2 one pass per rule**
   - Step 1: scan once and give every paragraph a role (H1/H2/BODY/SOURCE …). This is the core; `--dump` lets a human check it.
   - Step 2: one pass per FORMAT_RULES rule (R15 guide text → R01 style → R02 font → …). Each pass reads the role table, **edits XML immediately** when the value differs,
     and records `Change(rule_id, key, old, new, paragraph)` (later passes see earlier results).
   - Step 3: group Change records per paragraph into memos and the change report.
   - Pros: rule ↔ code ↔ memo 1:1, rules can be toggled for testing, order dependencies (split line breaks before formatting …) managed explicitly.
   - "What must not be there" is handled the same way: each pass overwrites **any value** different from the role's expected value (e.g. 4pt after → 0, body bold → off).
     Hidden formatting not covered by rules (italic, underline, cell shading …) is reset by R13.

No separate branch to compare the approaches.

### Pass order (dependencies)
```
parse → classify (roles) → R15 guide text → R16 page numbers → R20 fill empty category → R17 split line breaks → R19 경영서 name order → R10 leading spaces → R11 spacing (text)
      → R07 objects (incl. paragraph split; structural, so before format rules) → R01 style → R02 font
      → R03 size/bold → R13 restore defaults → R04 align → R05 indent → R06 spacing → R08 sources
      → R18 blank line above titles / between long bodies → R14 cover/TOC → memo → save   # R09 blank-line cleanup dropped: blank lines never deleted [U] 2026-11-06
```

---

## Architecture (hwpx-xml branch)

```
hra_text/
  cli.py              # hra-fix convert | dump | fix | compare
  convert.py          # hwp → hwpx (calls the hwp2hwpx Java library)
  document.py         # Document: package + header + paragraph list (+roles), touched (edited paragraphs), save
  engine.py           # run_rules: runs registered rules in rules.base.ORDER
  compare.py          # our result vs the human-corrected version: pair paragraphs by text → compare formats
  fixer.py            # fix_document: fix one file → _피드백 (memos) + _수정본 (no memos) + _변경내역
  hwpx/
    package.py        # zip open/save (mimetype uncompressed and first, everything else preserved)
    header.py         # charPr/paraPr/style/font registry: "find the ID of this property combination / create if missing"
    section.py        # walk paragraphs/runs/tables/pictures, text-range positions (paths)
    edit.py           # change char/para shape (derive → swap IDRef), delete layout cache
    memo.py           # insert/remove fieldBegin(MEMO)/fieldEnd XML (strip_memos), number, author, time
  model.py            # Change (record left by rules)
  memo.py             # Change → memo plan (1 per body paragraph / table, blank lines merged) → text (full first time, short after)
  classify.py         # role classification (FORMAT_RULES §1)
  rules/
    __init__.py       # REGISTRY, register (auto-loads r??_*.py)
    base.py           # Rule(RULE_ID, NAME, apply(doc) -> list[Change]), ORDER (pass order)
    r01_style.py … r20_category.py   # R12 deferred (FORMAT_RULES §6)
    spacing_dict.tsv  # R11-b correction dictionary
    memo_templates.py # FORMAT_RULES §2 memo texts (checked by the sync test)
  dump.py             # per-paragraph role/format table
  layout.py           # paragraph line-count estimate (glyph widths, R18-f)
  report.py           # change report text
tests/
  conftest.py         # builds synthetic hwpx fixtures (no personal data)
  test_package.py     # open and save leaves content identical
  test_header.py / test_classify.py / test_convert.py
  test_rules.py       # rule behavior + local sample regression (our result vs user's version: 0 differences beyond the known-miss list)
  test_rules_sync.py  # FORMAT_RULES ↔ code sync check
```

### Key implementation points
- **charPr/paraPr are shared objects**: editing a charPr to resize one paragraph changes everything using that ID. Always build "original properties + change" as a new combination →
  reuse an existing identical one or add it to the header → swap only the run's IDRef.
- **linesegarray**: the layout cache (line-break positions). On save, remove `hp:linesegarray` from **every paragraph** (Hangul recomputes on open) [U] 2026-11-11 —
  files made by non-Hangul tools have rough caches by character count (e.g. every 61 chars), so untouched paragraphs broke oddly and spacing widened.
- **Memo ranges**: to put a memo on a text range, split runs and insert fieldBegin/fieldEnd controls. Sample structure:
  `hp:ctrl > hp:fieldBegin[type=MEMO] > hp:parameters + hp:subList > hp:p` … `hp:ctrl > hp:fieldEnd[beginIDRef]`.
- **Paragraph margin units**: `hh:paraPr` margins/line spacing exist twice, in `hp:switch` `hp:case` (1pt=100) and `hp:default` (1pt=200). Set both to the same pt (FORMAT_RULES §0 ※).
- **Text extraction**: read the tail text after `hp:tab`/`hp:lineBreak` inside `hp:t` too.
- **Keep the original**: never overwrite the input file.
- **Two results** [U] 2026-11-02: `{원본명}_피드백.hwpx` (memos, for checking) + `{원본명}_수정본.hwpx` (no memos, final/merge) + `_변경내역.txt`.
  `fix_document` in `hra_text/fixer.py` is shared by CLI, window and mail (save with memos → strip all memos from the same document → save).
- **Memo policy**: a memo per fix — 1 per body paragraph, 1 per table, blank lines merged into the next text paragraph's memo, identical to the previous memo → `- 같은 수정: 아래 … n개` on it.
  **Keyword wording** [U] 2026-11-03: `수정사항` / `표 안 문단 n개 수정` / `표 수정` + `- 항목: 이전 → 새`. Details in FORMAT_RULES §3.
- **Table position**: alignment of the paragraph outside a table stays as received; tables only get treat-as-char (R04, R07).
- **Inside tables** [U] 2026-11-03: font, style, size 10pt, paragraph/line spacing are **set**; alignment, bold, text color, cell shading stay **as received** (author's call).
  Book-intro tables are only the 2×2 merged tables under a '책 소개/저자 소개' level-1 title.
- **Template guide text**: red text (`#FF0000`) is guide text to delete (R15). White text on black in H1 cells and gray labels in the cover table are template design and stay (R13 exceptions).

### R12 (page breaks) — deferred
Deferred at the user's request (FORMAT_RULES §6). WSL has no Hangul layout engine, so page fill would have to be estimated; if resumed, first consider using Hangul's real layout on the hwp-com branch.

---

## Implementation plan (hwpx-xml)

| Step | Work | Done when |
|---|---|---|
| 0 | Environment: venv, `requirements.txt`, build hwp2hwpx (`scripts/build_hwp2hwpx.sh`, javac without Maven) | ✅ 2026-10-29 |
| 1 | Verify hwp→hwpx: convert 5 samples, compare per paragraph with the original read by pyhwp (text, style, size, bold, align, margins all match) → opens in Hangul (user) | auto compare ✅ / user check pending |
| 2 | hwpx I/O: open and save unchanged → opens in Hangul | ✅ test_package (real samples included) |
| 3 | Header registry + `hra-fix dump` (per-paragraph role/style/size/align table) | ✅ |
| 4 | Role classifier (FORMAT_RULES §1) | auto tests ✅ / sample role table user check pending |
| 5 | R01~R08 format rules + `fix`/`compare` | ✅ 2026-10-29. 기업실무: of 512 paired paragraphs, all differences were misses in the user's version (left-aligned table text, MS바탕글, 8.5pt, 10pt sources …). Re-run: 0 changes |
| 6 | Memo insertion + grouping | ✅ 2026-10-29 auto tests. After grouping: 기업실무 90, 경영서 27, 고전 6; all fieldBegin/End pairs match / **opening in Hangul pending** |
| 7 | R15 guide text, R16 page numbers, R09 blank lines (reduce only — dropped 2026-11-06), R10 leading spaces, R13 hidden format, R14 TOC check | ✅ 2026-10-29. 5 red guide spots deleted in the 고전 template, 경영서 feedback's blank-line remark reproduced, re-run: 0 changes/memos |
| 8 | R11 spacing (rules + dictionary) | ✅ 2026-10-29. Reproduces the user's 기업실무 fixes (직종별 유연근무제 제안, 경영학과 4학년, AI 시대 S2W의) + 5 run-together words in the dictionary |
| 9 | **Merged volume** (`hra-merge`, separate program) — see "Step 9 merge plan" | ✅ 2026-10-29 auto checks (references, pictures, fields, IDs: 0 problems, 0 memos) / **opening in Hangul pending** |
| 10 | **Release**: window app `HRA_Tool.exe` (format fix / merge / mail tabs, drag onto exe, `--mail-check`) + mail auto-fix `hra-mail`. Built in GitHub Actions (windows-latest) with jlink Java + PyInstaller → Actions Artifacts. Usage [docs/사용법.md](사용법.md) | ✅ 2026-11-02 Windows build OK (tests pass, exe fixed a synthetic doc, package ≈ 43MB) / **run on the user's PC pending** |

## Step 9 merge plan (2026-10-29 — user decisions applied)

Reference volume: `텍스트20261024 (1).hwpx` (local, not committed). Analysis:
- **Section 0 = cover**: 2 pictures + `HRA 20기` + `2026.10.24.(토)` + a picture. (It has a `BOTTOM_CENTER` page-number control, but the cover is copied as is, so untouched.)
- **Section 1, first page = schedule**: header cell (`HRA 20기` + date) + `■ 고전 명작 (9:00~12:00)` title/category/presenter table, one line `■ 특강 (13:00~14:00)`,
  `■ 경영서 리뷰 (14:00~)` title/presenter table, `■ 케이스 스터디 (~18:00)` title/presenter table.
- Then **each submitted document whole** (its ■ category, cover title, TOC, affiliation table), **each starting with a page break**. Page breaks inside documents stay.
- Body sections use page number `pos="NONE"` (none). The merge adds no page numbers.
- Formatting inside the volume mostly matches our rules (body 960/978 indent 10, all H2~H4 10, all table cells 0).

### User decisions [U] 2026-10-29
- **Merging is a separate program** `hra-merge` (separate from `hra-fix`, sharing only hwpx code).
- Flow: run `hra-fix fix` on submissions **one by one** → check `_피드백`, finish `_수정본` by hand if needed → merge the checked **`_수정본`** files with `hra-merge`. `hra-merge` does no formatting.
- **All memos are removed** when merging.
- Schedule: insert the reference volume's schedule **as is, then auto-edit it from the inputs**.
- Output **hwpx** is enough.

### Input (implemented) — minimal filling for now [U] 2026-10-29
```
hra-merge 파일1 파일2 … --cover 참고합본.hwpx [-o output/합본.hwpx] [--date "2026.11.07.(토)"]
hra-merge --order 합본순서.txt --cover 참고합본.hwpx      # one file per line, # comments
hra-merge 폴더 --cover …                                  # folder → by type (고전·에세이·경영서·기업실무) → filename order
hra-merge --list 합본.hwpx                                 # list documents in an existing volume (numbered)
hra-merge 늦은파일… --insert 합본.hwpx [--at 3] [-o …]      # insert before document 3 (end if omitted)
```
- Order: as given (the program can't know the order; the user decides).
- Date: `--date` changes the date on the cover and the schedule header cell. Without it: blanks `20  .   .   .(  )`.
- Schedule: fill **only the title cells** — 고전 documents' cover titles (essays excluded), 경영서 cover titles, 기업실무 cover titles. **Presenter cells and the talk stay empty.**
- Sessions without documents (e.g. no 경영서/기업실무 that day) are deleted whole. The talk always stays.
- Old documents and their pictures from the reference volume are deleted. Cover pictures stay.
- Detailed schedule input (presenters, categories …) can later move to a config file.
- **Already-filled cover** [U] 2026-11-20: if `--cover` is a file with only cover + schedule (no old documents after it, e.g. `HRA 20기 텍스트 표지.hwpx`), treat presenters/talk as filled and
  leave the schedule **as received**. The date changes only with `--date`. Given a past volume, only titles are refilled as above.
- **Inserting into an existing volume** [U] 2026-11-20 (late submissions): in the volume's body section, a **page break + `■` category line** paragraph marks a document start
  (schedule ■ session lines have no page break). `--list` shows numbers, categories and cover titles; `--at N` inserts before document N. Import is as in merging (memos removed etc.);
  cover, schedule and manual edits in Hangul stay. Output `합본이름_추가.hwpx` (the given volume isn't overwritten). Window: "합본에 끼워 넣기" tab.
  In the merge tab list, adding files with a row selected inserts them before that row.

### Implementation (hra_text/merge/)
- `cli.py` entry `hra-merge` · `core.py` keep schedule only, import pictures, import bodies · `headermap.py` renumber header IDs (reuse identical canonical forms, styles by name) ·
  `schedule.py` date, titles, session deletion · `insert.py` document list and insertion for existing volumes · `verify.py` reference checks (header IDs, pictures, field pairs, duplicate object IDs)

### Hard parts of merging hwpx — all implemented
1. **Renumber header IDs**: each document numbers charPr/paraPr/style/borderFill/font/numbering/bullet/tabPr separately. Map imported IDs onto the volume's header (reuse identical canonical forms — generalizes the existing `derive` comparison).
2. **Pictures (BinData)**: copy picture files with non-colliding names, fix the `content.hpf` list and `hc:img@binaryItemIDRef`.
3. **Section definitions**: drop `hp:secPr`, `hp:colPr` and page-number controls from the imported first paragraph; follow the volume's body section settings.
4. **Unique IDs**: renumber table/picture `id`, field `id/fieldid`, `zOrder` so they don't collide in the volume.
5. **Layout cache**: delete `hp:linesegarray` of imported paragraphs (Hangul recomputes).
6. **Memo removal**: delete MEMO fields (fieldBegin~fieldEnd controls) on import. Text stays.
7. **Schedule auto-edit**: replace date text; per-session table rows added/removed, cells merged, text filled.

### Verification
- Merging the same documents in the same order as the reference volume gives the same paragraph text order (extends `compare`).
- Picture count, page-break count, 0 memos, reopen-and-save doesn't break.
- The user opens it in Hangul.

## Step 10 release and mail structure (2026-10-29)
- `hra_text/paths.py`: dev folder vs release paths. Release: `HRA_Tool/runtime/bin/java.exe` (jlink, java.base + java.xml), `_internal/vendor/hwp2hwpx-cli.jar`.
- `hra_text/gui.py`: tkinter window (format fix / merge (▲▼ order, remembers reference volume) / mail). Given files as arguments it fixes without a window (drag onto exe);
  `--mail-check` checks mail once without a window (for Task Scheduler). `HRA_NO_DIALOG=1` = no dialogs (build checks).
- `hra_text/mail.py` (`hra-mail setup|check|watch`): Naver IMAP (imap.naver.com:993, app password), read-only (BODY.PEEK), UID state file against duplicates, first run starts from today's mail,
  **never replies**. Attachments → `받은파일/날짜/`, results → `결과/날짜/`, `처리기록.csv`. Settings/state in `%APPDATA%/HRA보고서도구/` (outside the repo).
- The cover template (reference volume) isn't bundled (public repo). The user picks it once; it's remembered.
- `RULE_MODULES` fixed list in `rules/__init__.py`: fallback when auto-discovery fails in the release. Update it when adding rule files (a test checks).
- exe error handling: `packaging/hra_tool.py` logs every error to `%APPDATA%/HRA보고서도구/error.log` (a windowed app stops with an error dialog on unhandled errors). Console output via `_echo` without encoding errors.
- Build: `.github/workflows/windows-build.yml` — build hwp2hwpx → tests → jlink → PyInstaller → exe fixes a synthetic doc → upload Artifacts. (No automatic public release.)
