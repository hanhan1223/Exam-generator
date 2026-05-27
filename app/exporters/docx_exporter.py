import json
from collections import OrderedDict
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, Twips

from app.exporters.base import BaseExporter

_SECTION_NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

_TYPE_DISPLAY = {
    "choice": "选择题",
    "multiple_choice": "选择题",
    "fill": "填空题",
    "blank": "填空题",
    "true_false": "判断题",
    "judge": "判断题",
    "short_answer": "简答题",
    "calculation": "计算题",
    "application": "应用题",
    "reading": "阅读理解",
    "composition": "作文题",
}

# Paper size in cm
_PAPER_SIZES = {
    "A4": (21.0, 29.7),
    "B5": (17.6, 25.0),
}


class DocxExporter(BaseExporter):
    """Exports a test paper as a Word (.docx) document with Chinese font support."""

    def export(self, paper, questions: list[dict], output_path: Path) -> Path:
        output_path.mkdir(parents=True, exist_ok=True)
        filename = f"{self._safe_filename(paper.title)}.docx"
        filepath = output_path / filename

        doc = Document()
        self._setup_page(doc, paper.format or "A4")
        self._set_default_style(doc)

        # Title
        self._add_title(doc, paper.title)

        # Exam info score table
        self._add_info_table(doc, paper)

        # Instructions
        if paper.instructions:
            self._add_instructions(doc, paper.instructions)

        # Questions grouped by section
        sections = self._group_by_section(questions)
        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            total_score = sum(q["score"] for q in section_questions)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)
            per_score = section_questions[0]["score"]

            self._add_section_header(
                doc,
                f"{section_num}、{type_label}（每小题{per_score}分，共{total_score}分）",
            )

            for i, q in enumerate(section_questions, 1):
                self._add_question(doc, i, q)

            section_idx += 1

        # Answer key on a new page
        doc.add_page_break()
        self._add_answer_key(doc, sections)

        doc.save(str(filepath))
        return filepath

    # ------------------------------------------------------------------
    # Page setup
    # ------------------------------------------------------------------

    def _setup_page(self, doc: Document, paper_format: str) -> None:
        section = doc.sections[0]
        width, height = _PAPER_SIZES.get(paper_format.upper(), _PAPER_SIZES["A4"])
        section.page_width = Cm(width)
        section.page_height = Cm(height)
        section.orientation = WD_ORIENT.PORTRAIT
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------

    def _set_default_style(self, doc: Document) -> None:
        style = doc.styles["Normal"]
        style.font.name = "SimSun"
        style.font.size = Pt(12)
        style.paragraph_format.line_spacing = 1.5
        # Set East Asian font
        rpr = style.element.get_or_add_rPr()
        rFonts = rpr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = style.element.makeelement(qn("w:rFonts"), {})
            rpr.insert(0, rFonts)
        rFonts.set(qn("w:eastAsia"), "SimSun")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _add_title(self, doc: Document, title: str) -> None:
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(12)
        run = para.add_run(title)
        run.bold = True
        run.font.size = Pt(16)
        run.font.name = "SimHei"
        self._set_east_asian_font(run, "SimHei")

    def _add_info_table(self, doc, paper) -> None:
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        cells = table.rows[0].cells
        labels = [
            f"学科：{getattr(paper, 'subject_name', '____')}",
            f"年级：{getattr(paper, 'grade_name', '____')}",
            f"时间：{paper.duration_min or '____'}分钟",
            f"总分：{paper.total_score}分",
        ]
        for cell, label in zip(cells, labels):
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(label)
            run.font.size = Pt(11)
            run.font.name = "SimSun"
            self._set_east_asian_font(run, "SimSun")

        doc.add_paragraph()  # spacer

    def _add_instructions(self, doc: Document, instructions: str) -> None:
        para = doc.add_paragraph()
        run = para.add_run("注意事项：")
        run.bold = True
        run.font.size = Pt(12)
        run.font.name = "SimHei"
        self._set_east_asian_font(run, "SimHei")

        for line in instructions.split("\n"):
            line = line.strip()
            if line:
                p = doc.add_paragraph(line, style="List Number")
                for r in p.runs:
                    r.font.size = Pt(12)
                    r.font.name = "SimSun"
                    self._set_east_asian_font(r, "SimSun")

        doc.add_paragraph()  # spacer

    def _add_section_header(self, doc: Document, text: str) -> None:
        para = doc.add_paragraph()
        para.paragraph_format.space_before = Pt(12)
        para.paragraph_format.space_after = Pt(6)
        run = para.add_run(text)
        run.bold = True
        run.font.size = Pt(14)
        run.font.name = "SimHei"
        self._set_east_asian_font(run, "SimHei")

    def _add_question(self, doc, index: int, question: dict) -> None:
        # Question text
        para = doc.add_paragraph()
        para.paragraph_format.space_before = Pt(4)
        para.paragraph_format.space_after = Pt(2)
        run = para.add_run(f"{index}. {question['content']}")
        run.font.size = Pt(12)
        run.font.name = "SimSun"
        self._set_east_asian_font(run, "SimSun")

        # Options for choice questions
        options = self._parse_options(question.get("options"))
        if options:
            opt_para = doc.add_paragraph()
            opt_para.paragraph_format.left_indent = Cm(1)
            for idx, opt in enumerate(options):
                letter = chr(65 + idx)
                if idx > 0:
                    opt_para.add_run("    ")
                opt_run = opt_para.add_run(f"{letter}. {opt}")
                opt_run.font.size = Pt(12)
                opt_run.font.name = "SimSun"
                self._set_east_asian_font(opt_run, "SimSun")

        # Answer blank
        blank_para = doc.add_paragraph()
        blank_para.paragraph_format.space_after = Pt(4)
        blank_run = blank_para.add_run("（　　）")
        blank_run.font.size = Pt(12)

    def _add_answer_key(self, doc, sections: OrderedDict) -> None:
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_para.paragraph_format.space_after = Pt(12)
        run = title_para.add_run("参考答案与解析")
        run.bold = True
        run.font.size = Pt(16)
        run.font.name = "SimHei"
        self._set_east_asian_font(run, "SimHei")

        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)

            heading_para = doc.add_paragraph()
            heading_run = heading_para.add_run(f"{section_num}、{type_label}")
            heading_run.bold = True
            heading_run.font.size = Pt(13)
            heading_run.font.name = "SimHei"
            self._set_east_asian_font(heading_run, "SimHei")

            for i, q in enumerate(section_questions, 1):
                ans_para = doc.add_paragraph()
                ans_run = ans_para.add_run(f"{i}. {q['answer']}")
                ans_run.font.size = Pt(12)
                ans_run.font.name = "SimSun"
                self._set_east_asian_font(ans_run, "SimSun")

                if q.get("explanation"):
                    exp_run = ans_para.add_run(f"　　{q['explanation']}")
                    exp_run.font.size = Pt(11)
                    exp_run.font.name = "SimSun"
                    exp_run.font.color.rgb = None  # default color
                    self._set_east_asian_font(exp_run, "SimSun")

            section_idx += 1

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def _set_east_asian_font(run, font_name: str) -> None:
        """Set the East Asian font on a run (required for Chinese character rendering)."""
        rpr = run._element.get_or_add_rPr()
        rFonts = rpr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = run._element.makeelement(qn("w:rFonts"), {})
            rpr.insert(0, rFonts)
        rFonts.set(qn("w:eastAsia"), font_name)

    @staticmethod
    def _parse_options(options) -> list[str] | None:
        if not options:
            return None
        if isinstance(options, list):
            return options
        if isinstance(options, str):
            try:
                parsed = json.loads(options)
                if isinstance(parsed, list):
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
        return None

    @staticmethod
    def _group_by_section(questions: list[dict]) -> OrderedDict:
        grouped: OrderedDict[str, list[dict]] = OrderedDict()
        for q in questions:
            key = q.get("section_name", "未分组")
            grouped.setdefault(key, []).append(q)
        return grouped

    @staticmethod
    def _safe_filename(title: str) -> str:
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in title)
        return safe.strip().replace(" ", "_")[:80] or "paper"
