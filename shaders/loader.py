"""GLSL shader loader with recursive #include resolution for moderngl."""

from __future__ import annotations

import re
from pathlib import Path

from config.specs import SHADERS_DIR

_INCLUDE_RE = re.compile(r'^\s*#include\s+"([^"]+)"\s*$')


def load_glsl(filename: str, base_dir: Path = SHADERS_DIR, add_version: bool = True) -> str:
    """Load a GLSL file and inline any relative #include directives."""
    path = base_dir / filename
    lines: list[str] = []
    if add_version:
        lines.append("#version 330 core")

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        match = _INCLUDE_RE.match(raw_line)
        if match:
            inc_name = match.group(1)
            lines.append(f"// --- begin {inc_name} ---")
            lines.append(load_glsl(inc_name, base_dir=path.parent, add_version=False))
            lines.append(f"// --- end {inc_name} ---")
        else:
            if add_version and raw_line.strip().startswith("#version"):
                lines.clear()
            lines.append(raw_line)

    return "\n".join(lines) + "\n"
