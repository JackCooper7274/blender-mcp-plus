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
from blmcp.tools.render_thumbnail_to_path_toolcode import Params
from mcp.server.fastmcp import FastMCP  # pylint: disable=import-error,no-name-in-module
from mcp.types import ToolAnnotations  # pylint: disable=import-error,no-name-in-module

_TOOL_CALL = toolcode_wrap_with_calling_convention(toolcode_load_from_filepath(__file__))


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        annotations=ToolAnnotations(
            title="Render Thumbnail to Path",
            destructiveHint=True,
        )
    )
    def render_thumbnail_to_path(
        output_path: str,
        long_edge: int = 320,
        samples: int = 16,
        subdivision_limit: int = 1,
        overwrite: bool = False,
    ) -> dict[str, object]:
        """
        Render a thumbnail using the scene camera and current render engine.

        Use a file name or subpath in Blender's MCP temporary directory,
        an absolute path, or // relative to a saved blend file. Missing
        directories are created. Match the scene's still image extension
        or omit it. Set *overwrite* to True to replace an existing image.

        *long_edge* sets the longer side in pixels (4 to 65536), keeping the scene aspect ratio.
        *samples* sets the render sample count for Cycles and EEVEE (at least 1).
        *subdivision_limit* caps render subdivision levels (0 to 32767).
        Render settings are restored when the job ends.
        """
        p = Params(
            output_path=output_path, long_edge=long_edge, samples=samples, subdivision_limit=subdivision_limit,
            overwrite=overwrite,
        )
        code = toolcode_format_call(_TOOL_CALL, p)
        return send_code(code, strict_json=True)
