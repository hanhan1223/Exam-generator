import json
from collections import OrderedDict
from pathlib import Path

from app.exporters.base import BaseExporter

_SECTION_NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

_TYPE_DISPLAY = {
    "choice": "选择题",
    "multiple_choice": "选择题",
    "fill": "填空题",
    "fill_blank": "填空题",
    "blank": "填空题",
    "true_false": "判断题",
    "judge": "判断题",
    "short_answer": "简答题",
    "calculation": "计算题",
    "application": "应用题",
    "reading": "阅读理解",
    "composition": "作文题",
    "essay": "作文题",
}


class MarkdownExporter(BaseExporter):
    """Exports a test paper as a well-formatted Markdown document."""

    def export(self, paper, questions: list[dict], output_path: Path) -> Path:
        output_path.mkdir(parents=True, exist_ok=True)
        filename = f"{self._safe_filename(paper.title)}.md"
        filepath = output_path / filename

        sections = self._group_by_section(questions)
        lines: list[str] = []

        # Title
        lines.append(f"# {paper.title}")
        lines.append("")

        # Exam information table
        lines.append(self._build_info_table(paper))
        lines.append("")

        # Instructions
        if paper.instructions:
            lines.append("**注意事项：**")
            lines.append("")
            for i, instr in enumerate(paper.instructions.split("\n"), 1):
                instr = instr.strip()
                if instr:
                    lines.append(f"{i}. {instr}")
            lines.append("")

        lines.append("---")
        lines.append("")

        # Sections with questions
        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            total_score = sum(q["score"] for q in section_questions)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)
            per_score = section_questions[0]["score"]

            lines.append(f"## {section_num}、{type_label}（每小题{per_score}分，共{total_score}分）")
            lines.append("")

            for i, q in enumerate(section_questions, 1):
                lines.append(f"**{i}.** {q['content']}")
                lines.append("")

                options = self._parse_options(q.get("options"))
                if options:
                    for idx, opt in enumerate(options):
                        letter = chr(65 + idx)
                        lines.append(f"    {letter}. {opt}")
                    lines.append("")

                lines.append("（　　）")
                lines.append("")

            section_idx += 1

        # Answer key
        lines.append("---")
        lines.append("")
        lines.append("## 参考答案与解析")
        lines.append("")

        section_idx = 0
        for section_name, section_questions in sections.items():
            section_num = _SECTION_NUMS[section_idx] if section_idx < len(_SECTION_NUMS) else str(section_idx + 1)
            q_type = section_questions[0].get("question_type", "")
            type_label = _TYPE_DISPLAY.get(q_type, section_name)

            lines.append(f"**{section_num}、{type_label}**")
            lines.append("")

            for i, q in enumerate(section_questions, 1):
                answer_line = f"{i}. **{q['answer']}**"
                if q.get("explanation"):
                    answer_line += f"　　{q['explanation']}"
                lines.append(answer_line)

            lines.append("")
            section_idx += 1

        filepath.write_text("\n".join(lines), encoding="utf-8")
        return filepath

    @staticmethod
    def _build_info_table(paper) -> str:
        rows = [
            f"| 总分 | {paper.total_score}分 |",
            f"| 时长 | {paper.duration_min or '不限'}分钟 |",
            f"| 试卷类型 | {paper.paper_type} |",
            f"| 纸张 | {paper.format or 'A4'} |",
        ]
        return "\n".join(["| 项目 | 内容 |", "| --- | --- |"] + rows)

    @staticmethod
    def _group_by_section(questions: list[dict]) -> OrderedDict:
        grouped: OrderedDict[str, list[dict]] = OrderedDict()
        for q in questions:
            key = q.get("section_name", "未分组")
            grouped.setdefault(key, []).append(q)
        return grouped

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
    def _safe_filename(title: str) -> str:
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in title)
        return safe.strip().replace(" ", "_")[:80] or "paper"
