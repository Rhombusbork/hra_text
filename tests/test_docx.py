import zipfile

from hra_text.docx import docx_to_md, kind_of

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _p(t):
    return f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>"


def _tbl(rows):
    return "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{_p(c)}</w:tc>" for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def test_docx_to_md(tmp_path):
    body = (_p("■ 고전명작") + _p("책 제목") + _tbl([["목차"], ["Ⅰ. 소개"]])
            + _tbl([["소    속", "HRA 20기 1조"], ["발 표 자", "홍길동"]])
            + _p("Ⅰ. 소개Ⅰ. 소개") + _p("1. 배경") + _p("1) 시대") + _p("본문입니다.") + _p("출처 : 어딘가")
            + _tbl([["구분", "값"], ["가", "1"]]))
    src = tmp_path / "HRA20_홍길동-고전(책).docx"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
        z.writestr("word/_rels/document.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
    md = docx_to_md(src, tmp_path / "w").read_text(encoding="utf-8")
    assert "제목: 책 제목" in md and "소속: HRA 20기 1조" in md and "발표자: 홍길동" in md
    for line in ("# Ⅰ. 소개", "## 1. 배경", "### 1) 시대", "본문입니다.", "> 출처 : 어딘가", "| 구분 | 값 |"):
        assert line in md.splitlines()
    assert "목차" not in md and "■" not in md
    assert kind_of(src.name) == "고전"
