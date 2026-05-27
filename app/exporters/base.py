from abc import ABC, abstractmethod
from pathlib import Path


class BaseExporter(ABC):
    """Abstract base class for all document exporters."""

    @abstractmethod
    def export(self, paper, questions: list[dict], output_path: Path) -> Path:
        """
        Export a paper to a specific file format.

        Args:
            paper: Paper ORM object with title, paper_type, total_score,
                   duration_min, format, instructions, and relationships.
            questions: List of dicts, each containing:
                - content (str): Question text.
                - options (str | None): JSON string of options, e.g. '["A","B","C","D"]'.
                - answer (str): Correct answer.
                - explanation (str | None): Explanation text.
                - question_type (str): e.g. 'choice', 'fill', 'short_answer'.
                - section_name (str): e.g. '选择题', '填空题'.
                - score (float): Points for this question.
                - sort_order (int): Display order.
            output_path: Directory where the exported file should be saved.

        Returns:
            Path to the generated file.
        """


class ExporterFactory:
    """Factory that creates the appropriate exporter for a given format."""

    _registry: dict[str, type[BaseExporter]] = {}

    @classmethod
    def register(cls, format_name: str, exporter_class: type[BaseExporter]) -> None:
        cls._registry[format_name.lower()] = exporter_class

    @classmethod
    def create(cls, format: str) -> BaseExporter:
        key = format.lower()
        if key not in cls._registry:
            # Lazy-load built-in exporters on first use
            cls._load_builtins()
        if key not in cls._registry:
            raise ValueError(
                f"Unsupported export format: '{format}'. "
                f"Available: {', '.join(sorted(cls._registry))}"
            )
        return cls._registry[key]()

    @classmethod
    def _load_builtins(cls) -> None:
        from app.exporters.markdown_exporter import MarkdownExporter
        from app.exporters.docx_exporter import DocxExporter
        from app.exporters.pdf_exporter import PdfExporter

        cls._registry.setdefault("markdown", MarkdownExporter)
        cls._registry.setdefault("md", MarkdownExporter)
        cls._registry.setdefault("docx", DocxExporter)
        cls._registry.setdefault("pdf", PdfExporter)
