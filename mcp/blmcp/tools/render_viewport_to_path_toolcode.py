# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tool-code for rendering a specific 3D viewport."""

__all__ = (
    "Params",
    "Result",
    "main",
)

from typing import NamedTuple

# @include_begin: ../tools_helpers/render_output.py
from blmcp.tools_helpers.render_output import Result, render_to_path
# @include_end


class Params(NamedTuple):
    output_path: str
    area_index: int | None = None
    overwrite: bool = False


def main(params: Params) -> Result:
    import bpy  # pylint: disable=import-error,no-name-in-module

    context = bpy.context
    if bpy.app.background or context.window is None:
        return Result("error", message="A 3D viewport requires a Blender window. Use render_scene_to_path instead.")

    areas = context.window.screen.areas
    index = params.area_index
    if index is None:
        candidates = [
            (i, a) for i, a in enumerate(areas) if a.type == "VIEW_3D" and not a.spaces.active.region_quadviews
        ]
        if not candidates:
            return Result("error", message="No single 3D viewport available. Open a 3D view or leave quad view.")
        index, area = max(candidates, key=lambda item: (item[1] == context.area, item[1].width * item[1].height))
    elif not 0 <= index < len(areas) or areas[index].type != "VIEW_3D":
        return Result("error", message="Choose a VIEW_3D area_index from get_screenshot_of_window_as_json.")
    else:
        area = areas[index]

    space = area.spaces.active
    if space.region_quadviews:
        return Result("error", message="Choose a single 3D viewport or leave quad view.")
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if region is None:
        return Result("error", message="The selected viewport has no window region.")
    if space.shading.type == "RENDERED" and context.scene.render.engine == "CYCLES":
        return Result("error", message="Cycles rendered shading is unsupported. Use Solid or Material Preview.")

    image = render_to_path(params.output_path, params.overwrite, viewport=(area, region))
    assert isinstance(image, Result)
    return image._replace(area_index=index)
