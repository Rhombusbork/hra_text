# hra-write: draft (.md) → report (hwpx)

The tool Claude uses when **writing a new** Korean report (고전·경영서·기업실무 text). Reading and editing hwpx XML directly costs many tokens, so
Claude writes **only a markdown draft**; formatting comes from cloning a well-fixed existing report (template), then `hra-fix` finishes. [U] 2026-11-17
The report text itself is written in Korean.

## Steps

1. Pick a well-fixed report of the same kind (`…_수정본.hwpx`) as template. E.g. 고전 → `~/hra/classic/HRA20_송채은-고전(햄릿)(1)_수정본.hwpx`.
   Template hwpx files contain student names — never put them in the repo.
2. Write the draft `.md` (format below). Put images in a folder next to the draft and use relative paths.
3. `hra-write <틀.hwpx> <원고.md> -o out/<파일명>.hwpx`
4. `hra-fix fix out/<파일명>.hwpx -o out` → `_수정본.hwpx` is the submission; check with `_변경내역.txt`.
5. Open in Hangul and only eyeball image sizes and page breaks.

No need to open the template hwpx. If you must check, look only at `hra-fix dump` output (don't read XML).

## Draft format (parsed by hra-write — keep the syntax exactly)

```
---
제목: 리바이어던              # big cover title
소속: HRA 20기 1조            # right cells of cover-table rows 1~4 (template row order: 소속, 발표자, 담당교수, 발표일)
발표자: 약학과 2학년 허영준
담당교수: ○○○ 교수님
발표일: 2026. 11. 21. (토)
---
# Ⅰ. 작품 및 작가 소개        → H1 (black band table). The TOC is built from the H1 list
[소개: 리바이어던 | 자료/book.jpg]   → intro table (title cell + image cell + body cell)
본문 문단…                    → intro table body
> 출처: …                      → source inside the intro table (8pt, right)
[/소개]
## 1. 당시 배경               → H2 (starts with "number.")
### 1) 정치적 배경            → H3
#### ① 엘리자베스 1세         → H4
본문 문단                     → BODY (one line = one paragraph)
> 출처: …                      → source paragraph
[그림: 화면/a.png, 화면/b.png | 설명]  → body image paragraph (centered, treat-as-char, several images on one line) + "그림 n. 설명" paragraph
<!-- 주석 -->                 → ignored
```

- Blank lines only separate. One blank paragraph is auto-inserted before titles (H1~H4) and intro tables; blank lines between paragraphs are set by `hra-fix` R18.
- Images (jpg/png) fit the template image cell's width, height by ratio. The template's old images (BinData) are deleted.
- Body images (`[그림: …]`): tall ones (phone screens, height/width > 1.3) get 85mm height, others 150mm width. Figures numbered in draft order. Captions are inserted centered,
  and `hra-fix` treats them as FIGURE_CAPTION (center, indent 0). [2026-12-08]
- The cover's ■ category line comes from the template. For a different kind, use a template of that kind.

## Word (.docx) submissions [U] 2026-12-11

`hra-fix fix 제출본.docx` gives `_피드백`/`_수정본` just like hwp. Internally: docx → draft (.md, `hra_text/docx.py`) → `hra-write` → fix.
Template via `--template`, or from a `틀/` folder (current dir, next to the input, or above it): an hwpx whose filename contains the kind (고전·경영서·기업실무; essays use 고전).
Carried over: cover title, affiliation table, intro table (image + text), Ⅰ./1./1)/① titles, body, sources/references, tables. TOC and ■ category line come from the template.
Bold and colors are not carried over. For body tables the model is a table without images from the template; if none, the intro table with its image removed.

## Not yet / limits

- Body tables (`| a | b |`) are modeled on the template body's first table (≥ 2 rows and 2 columns) (first row = header row, column widths by character count). No table in the template → one body line per row. [2026-12-01]
- The cover info table is found by left-cell labels (소속·조원·발표자·담당교수·발표일, spaces ignored). `조원: A; B` split by `;` gives one person per line. [2026-12-01]
- Roles missing from the template (e.g. source paragraphs in the 기업실무 template) clone a body paragraph; `hra-fix` fixes the format.
- Partial character formats such as bold or italic.
- Finding template roles: the table right after the first `Ⅰ.` H1 table is the intro table; the first `1.`/`1)`/`①`/`출처`/body paragraphs after it are the models for each role.
  If a template differs from this shape, edit the "틀 문단 고르기" part of `write.py`.
