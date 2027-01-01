# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

# pylint: disable=C0114  # See tool doc-string.

__all__ = (
    "register",
)

import base64

from blmcp.tools_helpers import (
    toolcode_format_call,
    toolcode_load_from_filepath,
    toolcode_wrap_with_calling_convention,
)
from blmcp.tools_helpers.connection import send_code
from blmcp.tools.get_screenshot_of_window_as_image_toolcode import Params
from mcp.server.fastmcp import FastMCP, Image  # pylint: disable=import-error,no-name-in-module
from mcp.types import ToolAnnotations  # pylint: disable=import-error,no-name-in-module

_TOOL_CALL = toolcode_wrap_with_calling_convention(toolcode_load_from_filepath(__file__))


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        annotations=ToolAnnotations(
            title="Get Window Screenshot",
            readOnlyHint=True,
        )
    )
    def get_screenshot_of_window_as_image(
        size_limit_in_bytes: int = 0,
        max_width: int = 0,
        max_height: int = 0,
        crop: list[int] | None = None,
    ) -> Image:
        """
        Take a screenshot of the entire Blender window and return it as a PNG image.

        Optional *crop* is [x, y, width, height] in original pixels from the
        bottom left of the window. After cropping, *max_width* and *max_height*
        bound the PNG in pixels, preserving aspect ratio without enlarging it.
        Zero leaves that dimension unrestricted. *size_limit_in_bytes* may
        shrink the image further. Zero uses the default MCP byte budget.
        """
        p = Params(
            size_limit_in_bytes=size_limit_in_bytes, max_width=max_width, max_height=max_height, crop=crop,
        )
        response = send_code(toolcode_format_call(_TOOL_CALL, p), strict_json=True)
        if response.get("status") != "ok":
            raise RuntimeError(str(response.get("message", "Unknown error")))
        result = response["result"]
        assert isinstance(result, dict)
        if result.get("status") != "ok":
            raise RuntimeError(str(result.get("message", "Unknown error")))
        return Image(data=base64.b64decode(str(result["image_base64"])), format="png")
