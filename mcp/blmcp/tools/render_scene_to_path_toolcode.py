# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tool-code for rendering a still from the scene camera."""

__all__ = (
    "Params",
    "Result",
    "main",
)

from collections.abc import Callable
from typing import NamedTuple

# @include_begin: ../tools_helpers/render_output.py
from blmcp.tools_helpers.render_output import Result, render_to_path
# @include_end


class Params(NamedTuple):
    output_path: str
    overwrite: bool = False


def main(params: Params) -> Result | Callable[[], dict[str, object] | None]:
    return render_to_path(params.output_path, params.overwrite)
