# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Tool-code for capturing a window screenshot as PNG.
"""

__all__ = (
    "Params",
    "Result",
    "main",
)

import base64
import os
import tempfile
from typing import NamedTuple


class Params(NamedTuple):
    size_limit_in_bytes: int = 0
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

    with tempfile.TemporaryDirectory(prefix="blmcp_screenshot_") as tmpdir:
        filepath_screenshot = os.path.join(tmpdir, "screenshot.png")
        try:
            bpy.ops.screen.screenshot(filepath=filepath_screenshot)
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
