"""Data objects shared across the backend."""
from dataclasses import dataclass

from backend.resources import ResourceType


@dataclass(frozen=True)
class ClassRequest:
    """One class asking for resources (one unit of each listed type)."""
    class_id: str
    needs: frozenset = frozenset(ResourceType)   # default: all four
    lecture_seconds: float = 2.0

    def __post_init__(self):
        if not self.class_id:
            raise ValueError("class_id must not be empty")
        if not self.needs:
            raise ValueError("a class must need at least one resource")
        if self.lecture_seconds <= 0:
            raise ValueError("lecture_seconds must be positive")

    def ordered_needs(self):
        """Needed resources, in the fixed acquisition order."""
        return sorted(self.needs)
