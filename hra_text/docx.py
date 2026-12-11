"""워드(.docx) 제출본 → 원고(.md) → hra-write(틀 복제) → hwpx. 그 뒤는 hwpx 와 똑같이 hra-fix 가 교정한다.

틀(같은 종류의 잘 고쳐진 수정본 hwpx)은 학생 이름이 있어 저장소에 넣지 않는다. `틀/` 폴더(현재 폴더, 입력 파일 옆,
그 위 폴더 순)에서 파일 이름에 종류(고전·경영서·기업실무)가 들어간 hwpx 를 찾는다.
"""
from __future__ import annotations

import os
import re
import zipfile
from pathlib import Path

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R_EMBED = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
KINDS = ("에세이", "고전", "경영서", "기업실무")
SRC_RE = re.compile(r"^(출처|참고자료)\s*:")


class DocxError(Exception):
    pass


def kind_of(name: str) -> str | None:
    return next((k for k in KINDS if k in name), None)


def find_template(src: Path, template: Path | None = None) -> Path:
    if template:
        return Path(template)
    kind = kind_of(src.name)
    if kind is None:
        raise DocxError(f"파일 이름에서 종류(고전·경영서·기업실무)를 알 수 없습니다: {src.name}")
    if kind == "에세이":
        kind = "고전"
    for d in (Path.cwd() / "틀", src.parent / "틀", src.parent.parent / "틀"):
        hits = sorted(d.glob(f"*{kind}*.hwpx")) if d.is_dir() else []
        if hits:
            return hits[0]
    raise DocxError(f"'틀' 폴더에 {kind} 틀(hwpx)이 없습니다. --template 으로 직접 주세요")


def docx_to_md(src: Path, out_dir: Path) -> Path:
    """docx 의 표지·목차·소속 표·소개 표·제목·본문·표·출처를 hra-write 원고 형식으로 옮긴다. 그림은 out_dir/img/"""
    z = zipfile.ZipFile(src)
    x = etree.fromstring(z.read("word/document.xml"))
    rid = {r.get("Id"): r.get("Target") for r in etree.fromstring(z.read("word/_rels/document.xml.rels"))}
    (out_dir / "img").mkdir(parents=True, exist_ok=True)

    def text(p):
        o = []
        for e in p.iter():
            if e.tag == W + "t":
                o.append(e.text or "")
            elif e.tag == W + "tab":
                o.append("\t")
        return "".join(o).strip()

    def images(el):
        r = []
        for b in el.iter(A + "blip"):
            t = rid.get(b.get(R_EMBED))
            if t:
                n = os.path.basename(t)
                (out_dir / "img" / n).write_bytes(z.read("word/" + t.lstrip("/")))
                r.append("img/" + n)
        return r

    out, meta, title = [], {}, None
    for el in x.find(W + "body"):
        if el.tag == W + "p":
            t = text(el)
            if not t or t.startswith("■"):
                continue
            if title is None:
                title = t
                continue
            if re.match(r"^[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]\.\s", t):
                half = len(t) // 2  # 글상자 글자가 두 번 읽히는 경우
                out += ["", "# " + (t[:half] if len(t) % 2 == 0 and t[:half] == t[half:] else t)]
            elif re.match(r"^\d+\.\s", t):
                out += ["", "## " + t]
            elif re.match(r"^\d+\)\s", t):
                out.append("### " + t)
            elif re.match(r"^[①-⑳]", t):
                out.append("#### " + t)
            elif SRC_RE.match(t):
                out.append("> " + t)
            else:
                out.append(t)
                for im in images(el):
                    out.append(f"[그림: {im} | ]")
        elif el.tag == W + "tbl":
            rows = [tr.findall(W + "tc") for tr in el.iter(W + "tr")]
            cells = [[[text(p) for p in tc.iter(W + "p") if text(p)] for tc in r] for r in rows]
            flat = " ".join(" ".join(sum(r, [])) for r in cells)
            if flat.startswith("목차"):
                continue  # 목차는 hra-write 가 H1 으로 만든다
            if re.search(r"발\s*표\s*자", flat) and all(len(r) == 2 for r in cells):
                for r in cells:
                    if r[0] and r[1]:
                        meta[re.sub(r"\s", "", r[0][0])] = r[1][0]
                continue
            if len(rows) == 2 and len(rows[1]) == 2 and rows[1][0].find(".//" + A + "blip") is not None:
                out += ["", f"[소개: {' '.join(cells[0][0])} | {images(rows[1][0])[0]}]"]
                out += [("> " + t) if SRC_RE.match(t) else t for t in cells[1][1]]
                out.append("[/소개]")
                continue
            out.append("")
            for i, r in enumerate(cells):
                out.append("| " + " | ".join(" ".join(c) for c in r) + " |")
                if i == 0:
                    out.append("|" + "---|" * len(r))
            out.append("")
    fm = ["---", f"제목: {title or ''}"] + [f"{k}: {v}" for k, v in meta.items()] + ["---"]
    md = out_dir / "원고.md"
    md.write_text("\n".join(fm + out) + "\n", encoding="utf-8")
    return md


def docx_to_hwpx(src: Path, dst: Path, work: Path, template: Path | None = None) -> Path:
    from .write import build

    tpl = find_template(Path(src), template)
    md = docx_to_md(Path(src), Path(work))
    build(tpl, md, Path(dst))
    return Path(dst)
