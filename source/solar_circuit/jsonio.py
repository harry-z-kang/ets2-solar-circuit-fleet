"""Keep untyped JSON decoding at an explicit configuration boundary."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypeVar, cast

T = TypeVar("T")


def load_json(path: Path, schema: type[T]) -> T:
    """Read repository-owned JSON using its declared schema.

    This is a type assertion at the external-data boundary, not runtime schema
    validation. The repository/fleet validators check the relevant invariants.
    """
    value: object = json.loads(path.read_text(encoding="utf-8"))
    return cast(T, value)
