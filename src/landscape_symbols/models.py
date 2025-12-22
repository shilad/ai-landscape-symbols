"""Data models for landscape symbol generation."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Plant:
    """Represents a plant for symbol generation."""

    name: str
    common_name: str | None = None
    characteristics: str | None = None
    notes: str | None = None

    @property
    def display_name(self) -> str:
        """Return the best name for display/prompts."""
        if self.common_name:
            return f"{self.common_name} ({self.name})"
        return self.name


@dataclass
class GenerationResult:
    """Result of a symbol generation attempt."""

    plant: Plant
    success: bool
    image_path: Path | None = None
    image_base64: str | None = None
    attempts: int = 0
    evaluation_feedback: list[str] = field(default_factory=list)

    @property
    def last_feedback(self) -> str | None:
        """Return the most recent evaluation feedback."""
        return self.evaluation_feedback[-1] if self.evaluation_feedback else None
