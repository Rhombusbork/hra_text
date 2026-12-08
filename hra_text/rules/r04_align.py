"""R04. 정렬 (FORMAT_RULES R04 표). SOURCE 는 R08 이 처리.
개체 문단(표·그림을 담은 문단 = 표 위치)은 받은 대로 둔다."""

from ..hwpx.edit import change_para, para_align
from . import register
from .base import Rule

CENTER_ROLES = {"COVER_TITLE", "TOC_TITLE", "TOC_ITEM", "COVER_TABLE", "READING_TITLE", "FIGURE_CAPTION"}
RIGHT_ROLES = {"READING_BYLINE"}
# SOURCE 는 R08, OBJECT(표 위치)는 받은 대로 [U], EMPTY 는 정렬이 보이지 않으므로 그대로
# INTRO_BODY(책 소개 내용 칸)는 정렬·들여쓰기를 받은 대로 [U] 2026-10-29
# TABLE_CELL(일반 표 안 글자) 정렬도 받은 대로 [U] 2026-11-03
# AUTHOR_TAG·책 소개 표(INTRO_*)도 받은 대로 [U] 2026-11-03, 이름 줄 [U] 2026-11-04
NOT_HANDLED = {"REFLECTION_NAME", "SOURCE", "OBJECT", "EMPTY", "INTRO_TITLE", "INTRO_IMAGE", "INTRO_BODY", "TABLE_CELL", "AUTHOR_TAG"}


def expected_align(doc, para) -> str:
    if para.role in CENTER_ROLES:
        return "CENTER"
    if para.role in RIGHT_ROLES:
        return "RIGHT"
    return "JUSTIFY"


@register
class R04Align(Rule):
    RULE_ID = "R04"
    NAME = "정렬"

    def apply(self, doc):
        changes = []
        for p in self.formatted(doc):
            if p.role in NOT_HANDLED:
                continue
            want = expected_align(doc, p)
            have = doc.header.para(p.para_id).align
            if have != want and change_para(doc, p, para_align(want)):
                changes.append(self.change(p, "align", have, want))
        return changes
