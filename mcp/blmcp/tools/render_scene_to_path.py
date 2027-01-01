# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

# pylint: disable=C0114  # See tool doc-string.

__all__ = (
    "register",
)

from blmcp.tools_helpers import (
    toolcode_format_call,
    toolcode_load_from_filepath,
    toolcode_wrap_with_calling_convention,
)
from blmcp.tools_helpers.connection import send_code
from blmcp.tools.render_scene_to_path_toolcode import Params
from mcp.server.fastmcp import FastMCP  # pylint: disable=import-error,no-name-in-module
from mcp.types import ToolAnnotations  # pylint: disable=import-error,no-name-in-module

_TOOL_CALL = toolcode_wrap_with_calling_convention(toolcode_load_from_filepath(__file__))


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        annotations=ToolAnnotations(
            title="Render Scene to Path",
            destructiveHint=True,
        )
    )
    def render_scene_to_path(output_path: str, overwrite: bool = False) -> dict[str, object]:
        """
        Render a still from the scene camera using the current render settings.

        Use a file name or subpath in Blender's MCP temporary directory,
        an absolute path, or // relative to a saved blend file. Missing
        directories are created. Match the scene's still image extension
        or omit it. Set *overwrite* to True to replace an existing image.
        """
        p = Params(output_path=output_path, overwrite=overwrite)
        code = toolcode_format_call(_TOOL_CALL, p)
        return send_code(code, strict_json=True)
