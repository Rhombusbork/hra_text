# HRA report formatting rules (FORMAT_RULES)

This document is the single source of truth for **what the program checks, how it fixes it, and which memo it leaves**.
Code follows this document. To change a rule, **edit this document first**, then the code (procedure: [CLAUDE.md](../CLAUDE.md) "Always").
Memo texts, Korean patterns and role IDs are output/code literals — keep them verbatim.

- Evidence tags: `[T]` template (HRA20_0조-경영서/기업실무, HRA20_OOO-고전), `[F]` user feedback memos (경영서 _피드백.hwpx), `[D]` user before/after diff (기업실무 재제출→최종), `[U]` direct user instruction
- Status (`상태:`): `계획` (planned) → `구현` (implemented) → `검증` (verified, sample regression passes). Status refers to the **hwpx-xml branch implementation**. The test reads these Korean values.
- Rule IDs are never reused. Dropped/deferred rules move to §6.

---

## 0. Terms

| Term (Hangul program) | Shortcut | Meaning | HWPX XML location |
|---|---|---|---|
| **스타일** (style) | F6 | Named bundle of char + para shape. "바탕글" is a **style name** | `hp:p@styleIDRef` → `header.xml hh:style@name` |
| **글자 모양** (char shape) | Alt+L | Font, size, bold, color … | `hp:run@charPrIDRef` → `hh:charPr` |
| └ font | | 맑은 고딕 etc. | `hh:charPr/hh:fontRef@hangul,latin,...` → `hh:fontface/hh:font@face` |
| └ size | | pt × 100 (10pt = `1000`) | `hh:charPr@height` |
| └ bold | Ctrl+B | | presence of `hh:charPr/hh:bold` |
| └ color | | | `hh:charPr@textColor` |
| **문단 모양** (para shape) | Alt+T | Alignment, indent, margins, space before/after, line spacing | `hp:p@paraPrIDRef` → `hh:paraPr` |
| └ alignment | | justify/left/center/right | `hh:paraPr/hh:align@horizontal` = `JUSTIFY`/`LEFT`/`CENTER`/`RIGHT` |
| └ first-line indent | | mind the unit (※ below) | `hh:margin/hc:intent@value` |
| └ left/right margin | | mind the unit (※ below) | `hc:left`, `hc:right` |
| └ space before/after | | mind the unit (※ below) | `hc:prev`, `hc:next` |
| └ line spacing | | % | `hh:lineSpacing@type="PERCENT" @value` |
| **셀 음영** (cell shading) | 표 > 셀 테두리/배경 (L) | Table cell background | `hp:tc@borderFillIDRef` → `hh:borderFill/hc:fillBrush` |
| **머리행** (header row) | | First row of a table, e.g. "배경 / 제도의 목적" | `hp:tbl/hp:tr[1]` |
| **글자처럼 취급** (treat as char) | object properties | Table/picture sits inline like one character | `hp:tbl/hp:pos@treatAsChar`, `hp:pic/hp:pos@treatAsChar` = `1` |
| **쪽 번호** (page number) | 쪽 > 쪽 번호 매기기 | | `hp:ctrl/hp:pageNum`, `hp:autoNum[@numType=PAGE]` in header/footer |
| **메모** (memo) | 입력 > 메모 | Comment on a text range | `hp:ctrl/hp:fieldBegin@type="MEMO"` … `hp:fieldEnd` |

> ※ **Paragraph margin/spacing units (confirmed from samples and hwp2hwpx source)**: `hh:paraPr` margins are stored in two forms.
> - `hp:switch/hp:case[@required-namespace=".../HwpUnitChar"]/hh:margin` — **1pt = 100** (10pt = `1000`). What current Hangul reads. `unit="CHAR"` = character units.
> - `hp:switch/hp:default/hh:margin`, or a bare `hh:margin` without switch — **1pt = 200** (10pt = `2000`). Feedback files (saved by Hangul) use this.
> - Line spacing has the same structure (`hh:lineSpacing` in `hp:case` and `hp:default`). When fixing, set **both forms** to the same pt value.
>
> ※ **Text extraction**: `hp:t` may contain elements like `hp:tab`, `hp:lineBreak`. Include each element's tail text when reading.

> Example: "출처는 **바탕글 스타일**, **글꼴** 맑은 고딕, **글자 크기** 8pt, **정렬** 오른쪽"

---

## 1. Paragraph role classification

Every rule's expected value depends on what the paragraph is, so roles are classified first. Implementation: `hra_text/classify.py` (role ID constants must match this table).
`hra-fix dump <파일>` shows per-paragraph results.

| Role ID | Name | Criterion (first match from the top) | Basis |
|---|---|---|---|
| `SKIP` | not processed | memo content, header/footer, footnotes/endnotes, text-box paragraphs | — |
| `KEEP` | untouched | all visible text **8pt and paragraph right-aligned** (source lists, reference lists …). **No rule applies at all** (style, font, spacing, spacing-correction, guide text included) [U] 2026-11-03 | [U] |
| `GUIDE` | template guide text | **all** visible text red (`#FF0000`) (e.g. "본문내용(맑은 고딕, 10…)", "* 쪽 번호를 없앤 뒤…"). If only part is red (e.g. "■ 고전명작 **발표자용**"), the role is decided separately and R15 deletes only the red runs | [T][U] |
| `INTRO_TITLE` | book-intro table title cell | **Book-intro table** = a 2×2 table, first row merged, inside a region whose H1 contains **"소개"** (책 소개, 저자 소개, 작가 소개 …, spaces ignored). Regardless of document type or photos [U] 2026-11-03. Its first row — **format kept as received** | [T][U] |
| `INTRO_IMAGE` | book-intro table image cell | all paragraphs of the cell holding a picture (or a "그림" placeholder) | [T] |
| `INTRO_BODY` | book-intro table content cell | other cells of the book-intro table (source line = SOURCE) | [T] |
| `TOC_TITLE` | TOC title | the `목차` paragraph in the "목차" table | [T] |
| `TOC_ITEM` | TOC item | other paragraphs in the "목차" table (not H1 even if starting with `Ⅰ.`) | [T] |
| `COVER_TABLE` | cover info table | a table whose cell text (spaces removed) has 2+ of 소속/조원/발표자/담당교수/발표일 | [T] |
| `H1` | level-1 title | ① **paragraph with only white text inside a 1×1 table** (the template's black gradient cell), or ② starts with `Ⅰ.`~`Ⅹ.` | [T] |
| `SOURCE` | source/references | `^\s*(사진\s*)?(출처|참고 자료|자료)\s*:` (SOURCE even inside tables) | [T][F][U] |
| `FIGURE_CAPTION` | figure caption | `^\s*그림\s*\d{1,3}\s*[.:：]\s*\S` (e.g. `그림 1. 첫 화면`) and the previous text/object paragraph (skipping blank lines) is OBJECT [U] 2026-12-08 | [U] |
| `TABLE_CELL` | ordinary table paragraph | table-cell paragraphs not matched above | [D] |
| `CATEGORY` | category mark | starts with `■` (■ 경영서 / ■ 기업실무 / ■ 고전명작). From the second ■ on = start of the 고전 "함께읽기용" part | [T] |
| `EMPTY` | blank line | no text, no object | [F] |
| `OBJECT` | object paragraph | no text, only tables/pictures | [T][F] |
| `COVER_TITLE` | cover title | text paragraphs ≥ 20pt before the first H1 (cover area) | [T] |
| `READING_TITLE` | 함께읽기용 title | first text paragraph after the second ■. **In documents with no H1 (essays), the first text paragraph after the first ■** — essays use the 고전 '함께읽기용' format | [T] samples |
| `READING_BYLINE` | 함께읽기용 author line | the `HRA 20기 …` line in the 함께읽기용 part | [T] |
| `AUTHOR_TAG` | author tag | short paragraph (≤ 60 chars) containing `< >` with "작성자" inside and **≤ 30 chars inside the brackets**. E.g. `<9~58.p 작성자: 김지섭>`, `<262~298p 작성자 : 오현주><p.262~298>`. Far-apart `<`·`>` (like `<책 제목>` in body text) don't count. Longest sample 25 chars — **format kept as received** [U] 2026-11-03 | samples [U] |
| `H2` | level-2 title | `^\s*\d{1,3}\.(?!\d)\s*\S` (e.g. `1. `, `068. `; decimals like `1.5` excluded) — up to three digits [U] 2026-11-04. **Chapter numbers** `^\s*(제\s*)?\d{1,3}\s*장\s*[.:：]\s*\S` (e.g. `1장. 시작`, `제2장: 정의`) are level 2 too [U] 2026-11-10 — a period/colon must follow '장' right away (excludes body sentences like `5장에서…`, `14장은…`) | [T][U] |
| `H3` | level-3 title | `^\s*\d{1,3}\)\s*\S` (e.g. `1) `, `001) `) | [T] |
| `H4` | level-4 title | `^\s*[①-⑳]` | [T] |
| `REFLECTION_NAME` | name line | paragraph of only 2~4 Hangul chars equal to **a name written in the same document** — name sources: COVER_TABLE cells, the 함께읽기용 `HRA 20기 …` author line, `<… 작성자: …>` author tags. Position (inside the reflection area or not) is ignored [U] 2026-11-04 (e.g. `이예나` in the cover table's presenter cell) | samples [U] |
| `BODY` | body | text paragraphs not matched above | [T] |

---

## 2. 규칙 목록 (rule list)

Format per rule: **ID / target roles / expected value / detection / fix / memo template / basis / status**

Every rule both "adds the required format" and "**removes format that must not be there**": any value differing from the expected one is overwritten with it.

### R01. Style is always "바탕글"
- Target: everything (except inside memos)
- Expected: `styleIDRef` → `바탕글`
- Detect: paragraphs whose style name isn't `바탕글` (e.g. `본문`, `MS바탕글`, `제목 1`, `제목 2`)
- Fix: swap to the 바탕글 style ID. Char/para shapes are set explicitly by later rules
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [U][D][F] · 상태: 구현

### R02. Font is always "맑은 고딕"
- Target: all text (every language slot: Hangul, Latin, digits …)
- Expected: every language of `fontRef` → `맑은 고딕`
- Detect: other fonts (e.g. Calibri on a space before a title)
- Fix: swap to 맑은 고딕 (add to fontface if missing)
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [T] · 상태: 구현

### R03. Size and bold per role

| Role | Size | Bold |
|---|---|---|
| CATEGORY | 12pt | O |
| COVER_TITLE | 32pt | O |
| TOC_TITLE | 16pt | X |
| TOC_ITEM | 12pt | O |
| INTRO_TITLE, INTRO_IMAGE | **as received** [U] 2026-11-03 | **as received** |
| INTRO_BODY | 10pt | X |
| READING_TITLE | 12pt | O |
| READING_BYLINE | 11pt | X |
| COVER_TABLE | 11pt | O |
| H1 | 12pt | O |
| H2 | 12pt | O |
| H3 | 11pt | O |
| H4 | 10pt | X |
| REFLECTION_NAME | **as received** [U] 2026-11-04 | **as received** |
| BODY | **10pt** | **X (partial emphasis removed too)** |
| TABLE_CELL | 10pt | **as received** [U] 2026-11-03 |
| SOURCE | 8pt | X |
| FIGURE_CAPTION | 10pt | X |
| AUTHOR_TAG | **as received** [U] 2026-11-03 | **as received** |

- Scope: only runs with text (spaces included). EMPTY, OBJECT and GUIDE are not R03 targets. **SOURCE is handled by R08.**
- Note: the template says H4 is "10" though the description itself is written in 11pt. Follow the description (10pt).
- R03-a size: fix if it differs from the role's expected value. But **text already at 8pt keeps its size** [U] 2026-11-04 (references/source lists were growing to 10pt).
- R03-b bold: roles marked O get bold; roles marked X lose **all** bold (including bold words inside body text).
- R03-c table cells (TABLE_CELL) keep bold **as received** [U] 2026-11-03 (header-row emphasis left to the author). Size is set to 10pt.
- R03-d **body lines that look like titles** [U] 2026-11-10: lines classified as BODY because the number form is unknown, but written as titles, keep size and bold
  (case: a 경영서 submission's `1장. 시작` at 12pt bold became 10pt regular). When **all** hold:
  - a BODY paragraph in the body area (after the first H1), one line without line breaks, ≤ 40 chars without spaces, not ending with `.`
  - visible text **all bold** and largest glyph **≥ 12pt** (so it doesn't overlap 11pt name lines and level 3)
  - Handling: size and bold as received; style, font, alignment, spacing etc. still apply. Don't add the memo again if it's already there (re-fed output).
  - Memo: `- 확인 필요: 제목처럼 보이는 줄 '{text}' (크기·진하게 받은 대로)`
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [T][F][D][U] · 상태: 구현

### R04. Alignment

| Role | Alignment |
|---|---|
| COVER_TITLE, TOC_TITLE, TOC_ITEM, COVER_TABLE, READING_TITLE, FIGURE_CAPTION | center |
| SOURCE, READING_BYLINE | right |
| AUTHOR_TAG, INTRO_TITLE, INTRO_IMAGE, REFLECTION_NAME | **as received** [U] 2026-11-03 (name line 2026-11-04) |
| everything else (H1~H4, BODY …) | **justify** |
| TABLE_CELL (ordinary table text) | **as received** [U] 2026-11-03 (center/left left to the author) |
| OBJECT (paragraph holding a table/picture) | **as received (untouched)** |
| INTRO_BODY (book-intro content cell) | **as received** [U] 2026-10-29 (body-like; center/justify/indent left to the author; size etc. set by R03) |
| EMPTY | as received (alignment isn't visible) |

- **OBJECT paragraphs (= the paragraph outside a table = the table's own position) stay as received** [U] 2026-10-29. Tables only get treat-as-char (R07). Text **inside** tables follows TABLE_CELL.
  (History: position by table type → ordinary tables centered → left → finally 'untouched'.)
- SOURCE is handled by R08.
- INTRO_BODY: the template placeholder ("내용") is centered, but real content is justified [U] 2026-10-29.
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [U][F][D] · 상태: 구현

### R05. Indent and margins

| Role | First-line indent | Left/right margin |
|---|---|---|
| CATEGORY, COVER_*, TOC_*, H1, READING_TITLE, READING_BYLINE | 0 | 0 |
| H2, H3, H4, BODY | **10pt** (`2000`) | 0 |
| SOURCE | 0 | 0 |
| FIGURE_CAPTION | 0 | 0 |
| AUTHOR_TAG, INTRO_*, REFLECTION_NAME | **as received** [U] 2026-11-03 (name line 2026-11-04) | as received |
| OBJECT (table/picture paragraph) | **0 (no indent)** | 0 |
| TABLE_CELL | 0 | 0 |

- **INTRO_BODY indent stays as received** [U] 2026-10-29 (changed from unified 0pt).
- CATEGORY and COVER_TITLE indents are fixed to 0 but **get no memo** [U] 2026-10-29 (see §3).
- Table cells (TABLE_CELL) **unified to 0pt**. Book-intro tables (INTRO_*) as received [U] 2026-11-03. (History: on 2026-10-29 book-intro title/image cells were also unified to 0pt.)
- EMPTY is invisible, so untouched. SOURCE is handled by R08.
- Note: the user's feedback file mixes 0pt (ch. 4, 6, 9 …) and 10pt among level-2/3 titles. Follow the template (table above).
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [T][D][F] · 상태: 구현

### R06. Space before/after = 0, line spacing = 160%
- Target: everything (tables included)
- Expected: `prev=0`, `next=0`, `lineSpacing PERCENT 160`
- Detect: any other value (e.g. 4pt after, 1pt before/after, 110% line spacing)
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03 (tables included: tables copied from Word with 8pt after / 107% spacing also become 0 / 160%)
- Basis: [F][D] · 상태: 구현

### R07. Tables and pictures "treat as char" + no indent
- Target: every `hp:tbl`, `hp:pic` (nested included)
- Expected: `hp:pos@treatAsChar="1"`, indent 0 for the paragraph holding the object
- Caution (ordering): an object with treat-as-char off may be anchored somewhere other than where it shows. E.g. in the 경영서 sample, the book-intro table (floating) is anchored in
  **the same paragraph** as the `Ⅰ. 책 소개` title cell, **before** it. Just switching the option on pulls the table above the title.
  - Fix: if a floating object shares a paragraph with other objects/text and floats **relative to the paragraph** (`hp:pos@vertRelTo="PARA"`), move each object, in `vertOffset` order,
    **into a new paragraph after the original**, then switch treat-as-char on. (The original paragraph's text and inline objects are at the top, so "after" matches screen order.)
    If the paragraph has only several floating objects, the first stays in the original paragraph.
  - If objects floating relative to page/paper are mixed in, order can't be trusted: just switch the option on and ask for a position check by memo (change note: "배치 확인 필요").
  - New paragraphs copy the original's style and para shape (the object-paragraph shape already set by R04/R05).
- Memo: §3 basic form (`- 글자처럼 취급({kind}): 끔 → 켬`). If placement needs checking, add `- 확인 필요: {kind} 배치 (원래 쪽 기준 위치)`.
  The memo goes on the moved object (for a table, its first text paragraph).
- Basis: [T][F][U] · 상태: 구현

### R08. Sources and footnotes
- Target: SOURCE
- Expected: 바탕글 style / 맑은 고딕 / 8pt / right-aligned / indent 0 / no bold
- Handling: style, font, spacing by R01/R02/R06; R08 sets size, bold, alignment, indent/margins (R03~R05 skip SOURCE).
- Note: in the user's corrected example (기업실무 final) the `출처: [1] …` line is still 10pt, justified, indent 10 — a missed fix [U] 2026-10-29. In regression comparisons this line follows the rule, not the example.
- Memo: §3 basic form `- {item}: {old} → {new}` [U] 2026-11-03
- Basis: [T][U] · 상태: 구현

### (R09 blank-line cleanup — dropped, §6)
**Blank lines are never deleted** [U] 2026-11-06: some are intentional, so no rule deletes blank lines. Only R18 adds them (one line above 11/12pt lines) [U] 2026-11-11.
Other rules still set a blank paragraph's style, font and spacing (independent of line count).

### R10. Remove unnecessary leading spaces
- Target: H1~H4, BODY (author tags [U] 2026-11-03 and name lines [U] 2026-11-04 as received)
- Detect: leading spaces (space, full-width space, tab) — indent or right-push faked with spaces (e.g. `  5. 4장…`, 68 spaces before an author tag)
- Fix: remove leading spaces up to the first character (indent by R05, right alignment by R04)
- Memo: `- 문단 앞 공백: {old}칸 삭제`
- Basis: sample observation · 상태: 구현

### R11. Spacing/spelling (rules and dictionary)
- Target: all formatted paragraphs (cover and tables included; memos and guide text excluded)
- R11-a auto-fix only certain patterns: `(\S+학과)(\d+학년)` → `\1 \2` (e.g. 경영학과4학년 → 경영학과 4학년). Add other patterns when found.
- R11-b auto-fix entries in the dictionary `hra_text/rules/spacing_dict.tsv` (wrong<TAB>right). **The dictionary may change spacing only** (a test checks). Add new cases to it.
- R11-c not in the dictionary but **14+ Hangul chars without spaces**: don't fix, only a check memo (change record `check`). Don't add the same memo again.
- No general spacing-correction engine (library/AI) [U] (see §6 R11-d — R11-c here is a 'check memo', not an auto-correction engine).
- Memo: `- 띄어쓰기: '{old}' → '{new}'` / check: `- 확인 필요: 띄어쓰기 '{text}'`
- Basis: [D][U] · 상태: 구현

### R13. Remove wrongly applied extra formatting (restore defaults)
Formatting not named by the rules above is **reset to the template default when it differs.**
- Char shape: italic, underline, strikethrough, outline, shadow, emboss, engrave, super/subscript, text color (other than black), char shading, width ≠ 100%, letter spacing ≠ 0
- Para shape: paragraph border/background, "다음 문단과 함께" (keep with next)
- Tables: **cell background (shading) as received** [U] 2026-11-03. Text **color** in table cells (TABLE_CELL) **as received** too.
- Kept (exceptions): template design — black gradient background + white text in H1 cells, black cell background with gray (`#E5E5E5`) text for cover-table labels, the TOC table,
  gray background of the book-intro title cell. **Hyperlink color and underline.**
- White (`#FFFFFF`) background counts as no background.
- Not handled (for now): line-break unit (Hangul/English word), minimum space — defaults differ by document and aren't certain.
- Memo: `- {item}: 기본값으로` (e.g. `- 기울임: 기본값으로`)
- Basis: [U][F][T] (template-design exceptions confirmed [U] 2026-10-29) · 상태: 구현

### R14. TOC check (memo only, no auto-fix)
- Compare TOC items (TOC_ITEM) with body H1 titles in order (spaces ignored).
  - Text differs: `- 확인 필요: 목차 '{toc}' / 본문 '{h1}'`
  - Counts differ: `- 확인 필요: 목차 {toc}개 / 본문 1단위 타이틀 {h1}개`
- Notification only (change record `check`); if the TOC table already has this memo (re-fed output), don't add it again.
- Cover-table text format (center, 11pt bold, spacing 0) is set by R03/R04/R06.
- Basis: [D][U] · 상태: 구현

### R15. Delete template guide text (red text)
- Target: runs with color `#FF0000` (body and tables)
- Examples: `발표자용`, `함께읽기용`, `본문내용(맑은 고딕, 10, 들여쓰기 10)`, `* 표, 그림(들여쓰기 없음, 글자취급 체크)`, `* 쪽 번호를 없앤 뒤 보내주시기 바랍니다.`
- R15-b: regardless of color, also delete **template format-description parentheses** `(맑은 고딕, …)`. E.g. `■ 고전명작(맑은 고딕, 12, 진하게)` → `■ 고전명작`
  (강윤지's 고전 submission; the reference volume has them removed). Forms seen: `(맑은 고딕, 12, 진하게)`, `(맑은 고딕, 32, 진하게)`, `(맑은 고딕, 11, 진하게, 들여쓰기 10)`,
  `(맑은 고딕, 10, 들여쓰기 10)`, `(맑은 고딕, 8)` … — pattern `\(\s*맑은\s*고딕\s*,[^()]*\)`.
- Fix: delete text of red runs. If nothing remains and there's no object, control or page break, delete the whole paragraph (surrounding blank lines as received).
  Partly red paragraphs (e.g. `■ 고전명작 발표자용`) lose only the red text.
- Memo (on the next text paragraph if the paragraph was deleted, else on it): `- 삭제: 양식 안내 문구 '{text}'`
- Basis: [T][U] · 상태: 구현

### R16. Remove page numbers
- Target: whole sections (`hp:ctrl/hp:pageNum` page numbering **whose `pos` isn't `NONE`**, `hp:autoNum[@numType="PAGE"]` in headers/footers).
  `pos="NONE"` means "no page number" and stays (merged volumes' body sections use it).
- Template text: "쪽 번호를 없앤 뒤 보내주시기 바랍니다."
- Fix: delete the page-number control
- Memo (first text paragraph of the document): `- 삭제: 쪽 번호`
- Basis: [T] · 상태: 구현

### R17. Split title/body joined by line breaks
When **title and body lines are joined inside one paragraph by line breaks (Shift+Enter, `hp:lineBreak`)**, the role comes from the first line only and R03 sizes the whole paragraph alike
(e.g. a `28) …` title after body text became 10pt regular, body under `60) …` became 11pt bold). So before format rules, **split into real paragraphs (Enter) at the line breaks** [U] 2026-11-05
(one 경영서 submission: 12 paragraphs → 66; the user approved after seeing a draft).
- Target: outer paragraphs in the body area (from the first H1) with role H1~H4 or BODY. Not tables, cover, author tags, name lines.
- R17-a line roles: classify each line (except whitespace-only lines) by the §1 number forms (H1 `Ⅰ.`, H2 `1.`, H3 `1)`, H4 `①`); others are body.
- R17-b title look: **from the second line on**, a number form counts as a title only if the original text looks like one (≥ half of visible text bold or ≥ 11pt),
  so `1) …` lists written with Shift+Enter inside body text aren't mistaken for subheadings. (The first line uses the §1 role criteria.)
- Split condition: only when a paragraph has **two or more line roles**, turn all its line breaks into paragraph breaks. Single-role paragraphs (multi-line body only, breaks only at start/end) stay.
- Skip: paragraphs containing tables, pictures or controls (memo, field, section definition …).
- Fix: split paragraphs inherit the original style and para shape (page break on the first only); char shapes per run unchanged. Consecutive breaks become the same number of blank paragraphs
  (blank count as received). Leading spaces by R10, size/bold by R03, indent by R05.
- Memo (first split text paragraph): `- 줄바꿈(Shift+Enter) → 문단 나누기: 문단 {n}개로`
- Basis: [U] · 상태: 구현

### R18. One blank line above titles and between long body paragraphs
To divide text readably, there must be **at least one** blank line above a title line that follows content, and between long body paragraphs [U] 2026-11-11.
Basis: in the reference volume the user polished, 364 such mid-page spots have ≥ 1 line and only 19 have 0 (judged as misses). Title directly under title: all 62 have 0.
- Target lines (Y): outer paragraphs in the body area (after the first H1) that are **H2, H3, H4, REFLECTION_NAME, or title-looking lines (R03-d)**
  (H4 [U] 2026-11-11 — the user's edit spaced every `②` after body text). H1 (cell or text) is not a target [U] 2026-11-11.
- R18-a add: if the text paragraph right above Y (X, skipping blanks) is **content** (body, source, author tag, H4, table, picture …) and there are **0** blank lines between X and Y, add one.
- R18-b titles right under titles stay attached (only the top of a title group gets space) [U] 2026-11-11: don't add if X is H1 (cell/text), H2, H3, a name line, a title-looking line,
  ■ category, or a 함께읽기 title/author line (e.g. H3 right under H2, `①` right under H3, the first name right under the `Ⅳ. 느낀점` cell).
  If X is H4, attach only when Y is also H4 (`①`·`②` lists without body; 14 of 16 cases in the volume). H2/H3 after H4 get space.
- R18-f **between long body paragraphs** [U] 2026-11-11: if X and Y are both BODY and **either has 3+ lines**, add one blank line (the user spaced all 5 such cases). 1–2-line bodies stay.
  - Line-count estimate: stored line-break records are unreliable (§4), so compute from glyph widths — Hangul/full-width 1em, space 0.3em, digit 0.55em, Latin capital 0.62em, lowercase 0.52em,
    others 0.4em (width/letter-spacing applied); line width = body section paper width − left/right page margins − paragraph left/right margins; the first line narrower by the indent;
    assume only 95% of the width fills (word-wrap slack). On 742 body paragraphs of two Hangul-saved documents, the '3+ lines' decision matched all 742 (line counts themselves 98%).
- R18-c if 1+ lines already exist, leave them (neither delete nor add).
- R18-d tables, text boxes, cover and TOC aren't handled. Applies regardless of page breaks or page position [U] 2026-11-11.
- Inserted blank line: Y's style and para shape; char shape from Y's, set to 10pt regular.
- Memo (Y): `- 빈 줄: 위에 1줄 넣음`
- Basis: [U][D] · 상태: 구현

### R19. 경영서 reflection name order = cover member order
- Target: the final name-list region of ■ 경영서 documents — from the first name line (REFLECTION_NAME) to the next H1 (cell/text) or ■ category [U] 2026-11-11
  (in the reference volume, Team 3's 경영서 has the same order on the cover and in reflections).
- R19-a member order: from each line of the cover table's `조원` cell, Hangul words of 2~4 chars not ending in 학과/학년/학부/전공/대학 (e.g. `독일학과 3학년 송채은` → 송채은). No `조원` cell → rule not applied.
- R19-b blocks: text paragraphs from a name line up to the next name line (trailing blanks excluded) are one person's share and move as a whole. Blank-line slots between blocks stay.
- R19-c exceptions: names not on the cover go last in original order. If a name appears twice, don't reorder.
- R19-d missing people: cover members without a name line get a check memo (independent of ordering).
- Memo (first name line of the region): `- 느낀 점 순서: 표지 조원 순서로` / `- 확인 필요: 느낀 점에 없는 조원 '{names}'`
- Basis: [U][D] · 상태: 구현

### R20. Fill an empty ■ category line (from the filename)
- Target: documents with no ■ category line (CATEGORY) whose first body paragraph is blank — the submitter deleted only the `■ 고전명작` text and left the (12pt bold) line [U] 2026-11-20
  (강원석's 고전 『리바이어던』 submission: the first line was blank from the original hwp, so the merged volume judged its type as '기타').
- R20-a type comes from the **filename** (submission naming `hra20_이름-고전(책)` etc.): `에세이`/`고전` after `-`/`_` → `■ 고전명작`, `경영서` → `■ 경영서`, `기업실무` → `■ 기업실무` (searched in that order).
- Fix: put the category text into the first blank line. Size/bold are then set by R03 (CATEGORY 12pt bold).
- If the blank line's char shape has the guide-text color (red `#FF0000`), R15 would delete the inserted text, so change its color to black (강원석's blank first line was red).
- R20-b if the first paragraph isn't blank or the type can't be told from the filename, don't fix — only a check memo (first text paragraph of the document).
- The merge tool (`hra-merge`) also decides the type by the same filename rule when there's no ■ line (for files that skipped formatting).
- Memo: `- 분류 줄 비어 있음: '{new}' 넣음 (파일 이름 기준)` / `- 확인 필요: ■ 분류 줄 없음`
- Basis: [U] · 상태: 구현

---

## 3. 메모 (memo writing principles)

**Concise keywords for the changes instead of polite sentences** [U] 2026-11-03. Implementation: `hra_text/memo.py` (grouping, text), `hra_text/hwpx/memo.py` (XML insert/remove),
texts: `hra_text/rules/memo_templates.py`. Memos are written in Korean exactly as below.

### Format
```
수정사항
- 스타일: MS바탕글 → 바탕글
- 정렬: 왼쪽 → 양쪽
- 문단 아래 간격: 4pt → 0pt
- 같은 수정: 아래 문단 7개
```
- First line: `수정사항` for body paragraphs, `표 안 문단 {n}개 수정` if paragraphs inside a table were fixed, `표 수정` if only the paragraph holding the table was fixed (its indent, treat-as-char …).
- Basic line: `- {item}: {old} → {new}` (e.g. `- 들여쓰기: 0pt → 10pt`, `- 진하게: 끔 → 켬`). Rules with their own line follow "Memo" in §2 (deletion, spacing, check …).
- Repeated identical fix: `- 같은 수정: 아래 {what} {n}개` ({what} = 문단/표)
- Merged blank lines: `- 위쪽 빈 줄 {n}개: 같은 기준으로 수정`
- No help text or how-to hints (Alt T etc.).

### Where memos go (one per fix) [U]
| Fixed | Memo on | Count |
|---|---|---|
| body paragraph | all text of that paragraph | 1 per paragraph (several items as lines in one memo) |
| paragraph inside a table, paragraph holding a table | first text paragraph inside that table | **1 per table** |
| blank line | merged into the memo of the next text paragraph in the same area | — |
| picture-only paragraph | merged into the memo of the next text paragraph in the same area | — |

- **Repeated identical fixes get a memo only the first time** [U] 2026-10-29: if, in document order, the fix (rule, item, old, new) and kind (paragraph/table) equal the previous memo's,
  add no new memo; append a `같은 수정` line to the previous one. A different fix starts a new memo.
- Within one memo, identical content (rule, item, old, new) becomes one line.
- Order inside a memo: rule order (pass order, `docs/DESIGN.md`) → item order (deletion, paragraph split, spaces, spacing, treat-as-char, style, font, size, bold, hidden format,
  alignment, indent, left/right margin, space before/after, line spacing, TOC).
- **Fixes without memos** [U] 2026-10-29: **indent** fixes on cover ■ category (CATEGORY) and cover title (COVER_TITLE). They are fixed and recorded in the change list.
- Memo paragraphs use the document's `메모` style (else 바탕글). Author is `--author` (default `neoju`).
- Existing memos stay in `_피드백`, numbering continues after them. `_수정본` keeps no memos at all (§4).
- This document is the source of memo templates; `memo_templates.py` must match it (`tests/test_rules_sync.py`).

Common texts (the test compares them with this document): `수정사항` / `표 안 문단 {n}개 수정` / `표 수정` / `- {item}: {old} → {new}` / `- 같은 수정: 아래 {what} {n}개` / `- 위쪽 빈 줄 {n}개: 같은 기준으로 수정`

## 4. Input/output principles

- Never modify the original file. [U]
- hwp input is converted to an hwpx copy to work on.
- On save, **delete the line-break records (layout cache `hp:linesegarray`) of every paragraph** [U] 2026-11-11. Hangul recomputes them on open.
  Files made by other tools have rough records (e.g. every 61 chars), so even untouched paragraphs broke oddly and justified spacing widened (it looked fine after typing and deleting Enter).
- Outputs (same fixes, only memos differ) [U] 2026-11-02:
  - `{원본명}_피드백.hwpx` — a memo at every fix (for checking)
  - `{원본명}_수정본.hwpx` — **no memos** (final, used for merging). Memos from the original are removed too.
  - `{원본명}_변경내역.txt` — list of what was fixed
- Implementation: one `fix_document` in `hra_text/fixer.py` shared by the command line, the window and mail auto-fix.

---

## 5. Pending questions (Q) — when answered, apply to the rule and delete

(none)

## 6. Dropped/deferred rules

| ID | Content | Status | Reason |
|---|---|---|---|
| R12 | If content before an H1 (Ⅰ. Ⅱ.) fills > 50% of a page, start on the next page | **deferred** | [U] 2026-10-29 "일단 빼줘". Page fill can't be known exactly in WSL. If resumed, try the hwp-com branch (uses Hangul's real layout) |
| R09 | Blank-line cleanup (0 lines under titles, else at most 1) | **dropped** | [U] 2026-11-06 some blank lines are intentional, so blank-line counts stay as received (implemented 2026-10-29~11-05) |
| R11-d | General spacing-correction engine (library/AI) | **deferred** | [U] 2026-10-29 decided on rule/dictionary-based (a) as the default |

---

## 변경 이력 (change log — kept in original Korean)

| 날짜 | 변경 | 관련 코드 |
|---|---|---|
| 2026-12-08 | 역할 FIGURE_CAPTION(그림 설명) 신설: 그림·표 개체 문단 바로 다음 `그림 n.` 줄 → R03 10pt 보통, R04 가운데, R05 들여쓰기 0 [U] | classify.py, rules/r03_size_bold.py, rules/r04_align.py, rules/r05_indent.py |
| 2026-11-20 | R20 신설: ■ 분류 줄이 없고 첫 줄이 비어 있으면 파일 이름(고전·에세이·경영서·기업실무)으로 분류 글자를 넣음, 못 정하면 확인 메모. 합본 종류 판단도 같은 기준 [U] | rules/r20_category.py, rules/base.py, memo.py, memo_templates.py, report.py, merge/cli.py |
| 2026-11-11 | R18: 4단위 추가(4단위 다음 4단위는 붙임), R18-f 본문 사이 — 둘 중 하나라도 3줄 이상이면 1줄(줄 수는 글자 폭으로 추정), 제목 묶음은 맨 위만 띄움 [U] | rules/r18_blank_above.py, layout.py |
| 2026-11-11 | §4 저장 시 모든 문단의 레이아웃 캐시(linesegarray) 삭제 (고친 문단만 지우던 것 → 전부) [U] | hwpx/edit.py |
| 2026-11-11 | R18 신설: 내용 다음의 2·3단위·이름 줄·제목처럼 보이는 줄 위에 빈 줄이 없으면 1줄 넣음(제목 바로 아래 제목·1단위 제외, 쪽 위치 무관). R19 신설: 경영서 이름 나열 구역을 표지 조원 순서로, 빠진 조원 확인 메모. '빈 줄은 받은 대로' → '빈 줄은 지우지 않는다, 넣는 것은 R18뿐' [U] | rules/r18_blank_above.py, rules/r19_name_order.py, rules/base.py, memo.py, memo_templates.py, report.py |
| 2026-11-10 | §1 H2에 장 번호(`1장.`, `제2장:`) 추가. R03-d: 제목처럼 보이는 본문 줄(모두 진하게·12pt 이상·40자 이하 한 줄)은 크기·진하게 받은 대로 + 확인 필요 메모 [U] | classify.py, r03_size_bold.py, memo.py, memo_templates.py, report.py |
| 2026-11-06 | R09 빈 줄 정리 폐기 → §6. 빈 줄 수는 받은 대로 (일부러 띄운 빈 줄 존중). R15·R17 설명에서 R09 언급 삭제 [U] | rules/r09 삭제, rules/base.py, memo.py, memo_templates.py |
| 2026-11-05 | R17 신설: 줄바꿈(Shift+Enter)으로 제목·본문이 이어진 문단을 진짜 문단으로 나눔 (둘째 줄부터는 제목 모양일 때만 제목, 줄 역할이 두 가지 이상일 때만). 패스 순서 R16 다음 [U] | rules/r17_line_break.py, rules/base.py, memo.py, report.py |
| 2026-11-04 | §1 이름 줄(REFLECTION_NAME): 느낀 점/소감/후기 영역 조건 삭제 → 같은 문서의 표지 표·작성자 줄·작성자 표기에 적힌 이름과 같은 한글 2~4자 줄. 느낀 점 본문(REFLECTION) 역할은 BODY로 합침. 이름 줄 크기·진하게·정렬·들여쓰기·앞 공백은 받은 대로. 2·3단위 번호 세 자리(`068.`, `001)`)까지 [U] | classify.py, r03, r05, r10 |
| 2026-11-04 | R03-a: 이미 8pt인 글자는 크기를 바꾸지 않음 [U] | r03_size_bold.py |
| 2026-11-03 | §1 KEEP 역할: 이미 8pt·오른쪽 정렬인 문단은 어떤 규칙도 적용하지 않음 [U] | classify.py, rules/base.py, r11, r15 |
| 2026-11-03 | 작성자 표기: 꺾쇠 안 30자 이내 + '작성자'로 판별, 서식은 받은 대로. 느낀 점 이름 줄 11pt 진하게. 책 소개 표: 1단위 타이틀에 '소개'가 있으면, 제목·그림 칸 서식은 받은 대로 [U] | classify.py, r03, r04, r05, r10 |
| 2026-11-03 | R03: 느낀 점 이름 줄(REFLECTION_NAME) 크기·진하게는 받은 대로 (11pt→10pt로 바꾸던 것 중단) [U] | r03_size_bold.py |
| 2026-11-03 | §3 메모를 키워드 형식으로(`수정사항` + `- 항목: 이전 → 새`), 도움 문구 삭제. 표 안: 정렬·진하게·글자 색·셀 음영은 받은 대로, 글꼴·스타일·크기 10pt·간격/줄 간격은 맞춤 [U] | memo.py, memo_templates.py, r03, r04, r13 |
| 2026-11-03 | §1 책 소개 표 판별: '책 소개/저자 소개' 1단위 타이틀 아래만 (사진 유무 기준 삭제 — 기업실무 사진 표를 책 소개 표로 오인해 12pt로 바꾸던 문제) [U] | classify.py |
| 2026-11-02 | §4 출력: `_피드백.hwpx`(메모)와 `_수정본.hwpx`(메모 없음, 최종본)를 함께 만든다 [U] | fixer.py |
| 2026-10-28 | 최초 작성 (샘플 7종 분석 기반) | — |
| 2026-10-29 | 8단계 R11 구현: 학과·학년 패턴, 사전 7건(기업실무에서 발견), 14자 이상 붙은 한글은 확인 메모 | r11_spacing.py, spacing_dict.tsv |
| 2026-10-29 | INTRO_BODY 정렬·들여쓰기 받은 대로, CATEGORY·COVER_TITLE 들여쓰기는 메모 없이 수정 [U] | r04, r05, memo.py |
| 2026-10-29 | R15-b: 템플릿 서식 설명 괄호 `(맑은 고딕, …)` 삭제 (강윤지 고전 제출본에서 발견) | r15_guide.py |
| 2026-10-29 | R16: pos="NONE" 쪽 번호 설정은 그대로(보이지 않음). R05: 표 안·책 소개 표 0pt 통일 확정 [U] | r16_page_number.py |
| 2026-10-29 | 에세이(1단위 타이틀 없는 문서)를 함께읽기용 형식으로 분류(제목·작성자 줄을 본문으로 바꾸던 문제 수정). R04: 빈 줄 정렬은 그대로 | classify.py, r04_align.py |
| 2026-10-29 | 7단계: R09(줄이기만, ■ 앞 빈 줄 유지), R10, R13(문단 테두리·다음 문단과 함께·셀 배경 포함, 하이퍼링크 예외), R14(이미 지적한 메모 있으면 생략), R15(일부만 빨간 문단은 글자만), R16 구현 | rules/r09,r10,r13~r16 |
| 2026-10-29 | R04: 표 바깥 문단(표 위치)은 받은 대로 둠 [U]. §3: 바로 앞 메모와 같은 수정이면 메모 없이 앞 메모에 '아래 … n개도 같은 문제' [U] | r04_align.py, memo.py |
| 2026-10-29 | 6단계 메모: §3 묶는 방식(본문 문단당 1개·표당 1개·빈 줄은 다음 문단에 합침), §2 메모 문구를 구현과 일치(R03 {old}/{new}, R04 양쪽 안내 조건, R05 오른쪽 여백, R06 '0으로 수정했으니', R07 배치 확인, R08 {details}) | memo.py, hwpx/memo.py |
| 2026-10-29 | R04: 본문 속 일반 표 위치를 가운데로 했다가 왼쪽(양쪽 정렬)으로 되돌림 [U] | r04_align.py |
| 2026-10-29 | R01~R08 구현. R04: 개체 문단 정렬은 표 종류로(목차 가운데·표지 표 오른쪽). R03~R05는 SOURCE를 R08에 맡기고 EMPTY는 건드리지 않음. R07 문단 분리 방식 구체화 | rules/r01~r08, engine.py |
| 2026-10-29 | INTRO_BODY 양쪽 정렬 확정, 기업실무 예시의 출처 줄은 수정 누락(규칙 우선) 명시 | — |
| 2026-10-29 | §1 역할 확장(구현 기준): SKIP, TOC_TITLE/TOC_ITEM, INTRO_TITLE/IMAGE/BODY(책 소개 표), READING_TITLE/BYLINE(고전 함께읽기용). H1 판별에 '1×1 표 흰 글씨' 추가, SOURCE에 '사진 출처' 추가. R03~R05·R13 표에 새 역할 반영 | classify.py |
| 2026-10-29 | §0 단위 정정: 문단 여백은 hp:case(1pt=100)와 hp:default/일반(1pt=200) 두 형태로 저장됨. 텍스트 추출 시 hp:tab/hp:lineBreak tail 포함 | — |
| 2026-10-29 | Q4~Q7 해결: REFLECTION_NAME(이름 줄 10pt 진하게, 들여쓰기 10pt) 추가, AUTHOR_TAG 8pt 오른쪽 확정, R13 템플릿 디자인 예외 유지 확정, H4 10pt 근거 명시 | — |
| 2026-10-29 | 사용자 답변 반영: R12 보류, R11 규칙·사전 기반만, 고친 것마다 메모, 본문·표 볼드 금지, 표 안 바탕글/10pt/양쪽/셀 음영 제거, 원본 보존. R15(붉은 안내문 삭제), R16(쪽 번호 제거) 추가. 용어(셀 음영, 머리행, 글자 색) 추가 | — |
