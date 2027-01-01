# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tool-code for rendering a configurable thumbnail."""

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
    long_edge: int = 320
    samples: int = 16
    subdivision_limit: int = 1
    overwrite: bool = False


# @include_begin: _template_backup_attrs_and_assign_multi.py
from blmcp.tools._template_backup_attrs_and_assign_multi import _backup_attrs_and_assign_multi
# @include_end


def main(params: Params) -> Result | Callable[[], dict[str, object] | None]:
    import bpy  # pylint: disable=import-error,no-name-in-module

    scene = bpy.context.scene
    rd = scene.render
    if not 4 <= params.long_edge <= 65536:
        return Result(status="error", message="long_edge must be between 4 and 65536 pixels.")
    max_samples = 16777216 if rd.engine == "CYCLES" else 2147483647
    if not 1 <= params.samples <= max_samples:
        return Result(status="error", message="samples must be between 1 and {:d}.".format(max_samples))
    if not 0 <= params.subdivision_limit <= 32767:
        return Result(status="error", message="subdivision_limit must be between 0 and 32767.")

    # Keep the source aspect ratio, respecting Blender's four-pixel minimum.
    longest = max(rd.resolution_x, rd.resolution_y)
    obj_attrs: list[tuple[object, dict[str, object]]] = [
        (rd, {
            "resolution_x": max(4, rd.resolution_x * params.long_edge // longest),
            "resolution_y": max(4, rd.resolution_y * params.long_edge // longest),
            "resolution_percentage": 100,
            "use_simplify": True,
            "simplify_subdivision_render": params.subdivision_limit,
        }),
    ]
    if rd.engine == "CYCLES":
        obj_attrs.append((scene.cycles, {"samples": params.samples}))
    elif rd.engine in {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"}:
        obj_attrs.append((scene.eevee, {"taa_render_samples": params.samples}))

    return render_to_path(params.output_path, params.overwrite, settings=_backup_attrs_and_assign_multi(*obj_attrs))
