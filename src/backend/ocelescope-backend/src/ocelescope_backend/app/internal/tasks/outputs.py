from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

from ocelescope import OCEL, ResourceBase


@dataclass
class Output:
    value: OCEL | ResourceBase | tuple[Path, str] | Path
    name: str | None = None


TaskResult: TypeAlias = Output | list[Output] | tuple[Output, ...] | None
