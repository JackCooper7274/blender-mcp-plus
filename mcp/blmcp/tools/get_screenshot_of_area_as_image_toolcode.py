# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Tool-code for capturing a single area screenshot as PNG.
"""

__all__ = (
    "AreaUIType",
    "Params",
    "Result",
    "main",
)

import base64
import os
import tempfile
from typing import Literal, NamedTuple

# Rarely changes, regenerate with:
# `list(bpy.types.Area.bl_rna.properties["ui_type"].enum_items.keys())`
AreaUIType = Literal[
    # "EMPTY",  # Part of the enum but never visible to users.
    "VIEW_3D",
    "IMAGE_EDITOR",
    "UV",
    "ShaderNodeTree",
    "CompositorNodeTree",
    "GeometryNodeTree",
    "TextureNodeTree",
    "SEQUENCE_EDITOR",
    "CLIP_EDITOR",
    "DOPESHEET_EDITOR",
    "TIMELINE",
    "GRAPH_EDITOR",
    "NLA_EDITOR",
    "TEXT_EDITOR",
    "CONSOLE",
    "INFO",
    "TOPBAR",
    "STATUSBAR",
    "OUTLINER",
    "PROPERTIES",
    "FILE_BROWSER",
    "SPREADSHEET",
    "PREFERENCES",
]


class Params(NamedTuple):
    area_ui_type: AreaUIType | None = None
    size_limit_in_bytes: int = 0
    area_index: int | None = None
    max_width: int = 0
    max_height: int = 0
    crop: list[int] | None = None


class Result(NamedTuple):
    status: str
    image_base64: str | None = None
    message: str | None = None


# @include_begin: _template_image_downscale_to_size_limit.py
def _image_downscale_to_size_limit(
        tmpdir: str, filepath: str, size_limit_in_bytes: int, *,
        max_width: int, max_height: int, crop: list[int] | None,
) -> bytes:
    return b''
# @include_end


def main(params: Params) -> Result:
    import bpy  # pylint: disable=import-error,no-name-in-module
    from bpy import context  # pylint: disable=import-error,no-name-in-module

    if bpy.app.background:
        return Result(status="error", message="Screenshots are not available in background mode")

    window = context.window
    if window is None:
        return Result(status="error", message="No active window")
    screen = window.screen

    # Indices use the same order as get_screenshot_of_window_as_json.
    # Never silently fall back to a different area for an explicit index.
    if params.area_index is not None:
        if not 0 <= params.area_index < len(screen.areas):
            return Result(
                status="error",
                message="Invalid area_index {!r}. Refresh the layout with get_screenshot_of_window_as_json.".format(
                    params.area_index,
                ),
            )
        area = screen.areas[params.area_index]
        if params.area_ui_type is not None and area.ui_type != params.area_ui_type:
            return Result(
                status="error",
                message="area_index {:d} has type {!r}, expected {!r}. Refresh the window layout.".format(
                    params.area_index, area.ui_type, params.area_ui_type,
                ),
            )
    elif params.area_ui_type is not None:
        area = context.area
        if area is None or area.ui_type != params.area_ui_type:
            area = max(
                (a for a in screen.areas if a.ui_type == params.area_ui_type),
                key=lambda a: a.width * a.height,
                default=None,
            )
    else:
        return Result(status="error", message="Provide area_index or area_ui_type.")
    if area is None:
        available = sorted({a.ui_type for a in screen.areas})
        return Result(
            status="error",
            message="No area with type {!r} found. Available: {:s}".format(
                params.area_ui_type, ", ".join(available),
            ),
        )

    with tempfile.TemporaryDirectory(prefix="blmcp_screenshot_") as tmpdir:
        filepath_screenshot = os.path.join(tmpdir, "screenshot.png")
        with context.temp_override(window=window, area=area):
            try:
                bpy.ops.screen.screenshot_area(filepath=filepath_screenshot)
            except RuntimeError as ex:
                return Result(status="error", message=str(ex))

        try:
            image_data = _image_downscale_to_size_limit(
                tmpdir, filepath_screenshot, params.size_limit_in_bytes,
                max_width=params.max_width, max_height=params.max_height, crop=params.crop,
            )
        except ValueError as ex:
            return Result(status="error", message=str(ex))
        data = base64.b64encode(image_data).decode("ascii")

    return Result(status="ok", image_base64=data)
