"""Model light geometry and light-count-dependent preset recipes."""

from dataclasses import dataclass
from enum import StrEnum


class Recipe(StrEnum):
    """Closed set of light-count-dependent preset recipes."""

    RGBIC = "rgbic"


@dataclass(frozen=True)
class SectionLayout:
    """How a lamp's sections follow from its reported physical light count: `per_section` lights each, rounded up unless
    `round_up` is false, at least one and up to `max_sections`."""

    per_section: int
    max_sections: int
    round_up: bool = True
    max_lights: int | None = None

    def count(self, lights: int) -> int:
        raw = (lights + self.per_section - 1) // self.per_section if self.round_up else lights // self.per_section
        return min(max(1, raw), self.max_sections)


@dataclass(frozen=True)
class Geometry:
    """Logical section layout and nominal physical light count."""

    sections: int | SectionLayout
    lights: int | None = None
    fit_layered: bool = False
