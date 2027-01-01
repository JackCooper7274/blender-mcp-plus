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
from blmcp.tools.jump_to_view3d_object_data_by_name_toolcode import Params
from mcp.server.fastmcp import FastMCP  # pylint: disable=import-error,no-name-in-module
from mcp.types import ToolAnnotations  # pylint: disable=import-error,no-name-in-module

_TOOL_CALL = toolcode_wrap_with_calling_convention(toolcode_load_from_filepath(__file__))


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        annotations=ToolAnnotations(
            title="Focus on Object Data",
            destructiveHint=True,
        )
    )
    def jump_to_view3d_object_data_by_name(
        name: str,
        allow_edits: bool = False,
        preserve_selection: bool = True,
        preserve_mode: bool = True,
        padding: float = 1.2,
        area_index: int | None = None,
    ) -> dict[str, object]:
        """
        Move the 3D viewport to the object whose data block matches *name*.

        By default keep the active object, selection, mode and view orientation.
        Pass *area_index* from ``get_screenshot_of_window_as_json`` to target one
        3D viewport. Camera views and locked view centers are protected.
        *padding* is a framing factor of at least 1. Larger values leave more space.
        *allow_edits* permits revealing a hidden object and its collections.
        Set *preserve_selection* to False to select the target. Outside Object
        Mode this also requires *preserve_mode* to be False to exit the current mode.
        """
        p = Params(
            name=name, allow_edits=allow_edits, preserve_selection=preserve_selection,
            preserve_mode=preserve_mode, padding=padding, area_index=area_index,
        )
        code = toolcode_format_call(_TOOL_CALL, p)
        return send_code(code, strict_json=True)
