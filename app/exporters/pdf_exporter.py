import json
from collections import OrderedDict
from pathlib import Path

from fpdf import FPDF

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

_PAPER_SIZES_MM = {
    "A4": (210, 297),
    "B5": (176, 250),
}

_MARGIN_MM = 25


class _ExamPaperPDF(FPDF):
    """Custom FPDF subclass that adds a header with score info and auto-pagination."""

    def __init__(self, title: str, total_score: float, duration_min: int | None,
                 paper_format: str = "A4", **kwargs):
        w, h = _PAPER_SIZES_MM.get(paper_format.upper(), _PAPER_SIZES_MM["A4"])
        super().__init__(orientation="P", unit="mm", format=(w, h))
        self._title = title
        self._total_score = total_score
        self._duration_min = duration_min
        self._is_first_page = True
        self.set_auto_page_break(auto=True, margin=_MARGIN_MM)

    def header(self):
        if self._is_first_page:
            return  # First page has the title block rendered separately
        self.set_font("SimHei", size=9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, self._title, align="L")
        score_text = f"总分：{self._total_score}分"
        if self._duration_min:
            score_text += f"　　时间：{self._duration_min}分钟"
        self.cell(0, 8, score_text, align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-15)
        self.set_font("SimSun", size=9)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"- {self.page_no()} -", align="C")

    def mark_first_page_done(self):
        self._is_first_page = False


class PdfExporter(BaseExporter):
    """Exports a test paper as a PDF with full Chinese text support."""

    # Paths to Windows system fonts
    _FONT_DIR = Path(r"C:\Windows\Fonts")
    _FONTS = {
        "SimSun": _FONT_DIR / "simsun.ttc",
        "SimHei": _FONT_DIR / "simhei.ttf",
    }

    def export(self, paper, questions: list[dict], output_path: Path) -> Path:
        output_path.mkdir(parents=True, exist_ok=True)
        filename = f"{self._safe_filename(paper.title)}.pdf"
        filepath = output_path / filename

        pdf = _ExamPaperPDF(
            title=paper.title,
            total_score=paper.total_score,
            duration_min=paper.duration_min,
            paper_format=paper.format or "A4",
        )

        self._register_fonts(pdf)
        pdf.set_margins(_MARGIN_MM, _MARGIN_MM, _MARGIN_MM)
        pdf.add_page()

        # First page: title and info
        self._render_title_page(pdf, paper)
        pdf.mark_first_page_done()

        # Questions
        sections = self._group_by_section(questions)
        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            total_score = sum(q["score"] for q in section_questions)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)
            per_score = section_questions[0]["score"]

            self._render_section_header(
                pdf,
                f"{section_num}、{type_label}（每小题{per_score}分，共{total_score}分）",
            )

            for i, q in enumerate(section_questions, 1):
                self._render_question(pdf, i, q)

            section_idx += 1

        # Answer key on a new page
        pdf.add_page()
        self._render_answer_key(pdf, sections)

        pdf.output(str(filepath))
        return filepath

    # ------------------------------------------------------------------
    # Font registration
    # ------------------------------------------------------------------

    @classmethod
    def _register_fonts(cls, pdf: FPDF) -> None:
        for family, path in cls._FONTS.items():
            if path.exists():
                pdf.add_font(family, "", str(path), uni=True)
                pdf.add_font(family, "B", str(path), uni=True)
            else:
                # Fallback: try .ttf variant
                alt = path.with_suffix(".ttf")
                if alt.exists():
                    pdf.add_font(family, "", str(alt), uni=True)
                    pdf.add_font(family, "B", str(alt), uni=True)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _render_title_page(self, pdf: _ExamPaperPDF, paper) -> None:
        pdf.ln(10)
        pdf.set_font("SimHei", "B", 18)
        pdf.cell(0, 14, paper.title, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(8)

        # Info line
        pdf.set_font("SimSun", size=12)
        info_parts = [
            f"总分：{paper.total_score}分",
        ]
        if paper.duration_min:
            info_parts.append(f"时间：{paper.duration_min}分钟")
        info_line = "　　".join(info_parts)
        pdf.cell(0, 10, info_line, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(6)

        # Instructions
        if paper.instructions:
            pdf.set_font("SimHei", "B", 12)
            pdf.cell(0, 8, "注意事项：", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("SimSun", size=11)
            for line in paper.instructions.split("\n"):
                line = line.strip()
                if line:
                    pdf.multi_cell(0, 7, f"  {line}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(4)

        # Separator
        pdf.set_draw_color(0, 0, 0)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(6)

    def _render_section_header(self, pdf: FPDF, text: str) -> None:
        # Check if enough space for header + at least one question line
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()

        pdf.ln(4)
        pdf.set_font("SimHei", "B", 13)
        pdf.multi_cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    def _render_question(self, pdf: FPDF, index: int, question: dict) -> None:
        content = question["content"]
        options = self._parse_options(question.get("options"))
        option_lines = []
        if options:
            for idx, opt in enumerate(options):
                letter = chr(65 + idx)
                option_lines.append(f"    {letter}. {opt}")

        # Estimate total height needed for this question
        pdf.set_font("SimSun", size=12)
        line_h = 7
        needed = line_h  # question text (at least 1 line)
        # Estimate wrapped lines for question text
        text_w = pdf.get_string_width(f"{index}. {content}")
        usable_w = pdf.w - pdf.l_margin - pdf.r_margin
        needed += max(0, int(text_w / usable_w)) * line_h
        for ol in option_lines:
            ol_w = pdf.get_string_width(ol)
            needed += line_h + max(0, int(ol_w / usable_w)) * line_h
        needed += line_h  # blank line for answer
        needed += 6  # spacing

        # Page break if question won't fit
        if pdf.get_y() + needed > pdf.h - _MARGIN_MM:
            pdf.add_page()

        # Question text
        pdf.set_font("SimSun", size=12)
        pdf.multi_cell(0, line_h, f"{index}. {content}", new_x="LMARGIN", new_y="NEXT")

        # Options
        if option_lines:
            pdf.set_x(pdf.l_margin + 8)
            pdf.set_font("SimSun", size=12)
            pdf.multi_cell(0, line_h, "\n".join(option_lines), new_x="LMARGIN", new_y="NEXT")

        # Answer blank
        pdf.ln(1)
        pdf.set_font("SimSun", size=12)
        pdf.cell(0, line_h, "（　　）", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    def _render_answer_key(self, pdf: _ExamPaperPDF, sections: OrderedDict) -> None:
        pdf.set_font("SimHei", "B", 16)
        pdf.cell(0, 14, "参考答案与解析", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(6)

        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)

            if pdf.get_y() > pdf.h - 30:
                pdf.add_page()

            pdf.set_font("SimHei", "B", 12)
            pdf.cell(0, 8, f"{section_num}、{type_label}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

            pdf.set_font("SimSun", size=11)
            for i, q in enumerate(section_questions, 1):
                text = f"{i}. {q['answer']}"
                if q.get("explanation"):
                    text += f"　　{q['explanation']}"

                if pdf.get_y() > pdf.h - 20:
                    pdf.add_page()

                pdf.multi_cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")

            pdf.ln(3)
            section_idx += 1

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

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
