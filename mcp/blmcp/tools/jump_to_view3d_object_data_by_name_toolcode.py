# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Tool-code for focusing the 3D viewport on an object's data block.
"""

__all__ = (
    "Params",
    "Result",
    "main",
)

from typing import NamedTuple

# @include_begin: ../tools_helpers/view3d_focus.py
from blmcp.tools_helpers.view3d_focus import Params, focus_object
# @include_end


class Result(NamedTuple):
    status: str
    object: str | None = None
    data_name: str | None = None
    type: str | None = None
    location: list[float] | None = None
    message: str | None = None
    area_index: int | None = None


def main(params: Params) -> Result:
    import bpy  # pylint: disable=import-error,no-name-in-module

    if bpy.app.background:
        return Result(status="error", message="Not available in background mode")
    if bpy.context.window is None:
        return Result(status="error", message="No active window")

    target = None
    for obj in bpy.data.objects:
        if obj.data is not None and obj.data.name == params.name:
            target = obj
            break
    if target is None:
        return Result(
            status="error",
            message="No object found with data named {!r}".format(params.name),
        )

    try:
        index = focus_object(target, params)
    except (ValueError, RuntimeError) as ex:
        return Result(status="error", message=str(ex))

    return Result(
        status="ok",
        object=target.name,
        data_name=params.name,
        type=target.type,
        location=list(target.location),
        area_index=index,
    )
