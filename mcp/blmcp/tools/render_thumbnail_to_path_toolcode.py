# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Tool-code for configurable thumbnail rendering.
"""

__all__ = (
    "Params",
    "Result",
    "main",
)

import contextlib
import os
import typing
from collections.abc import Callable
from typing import NamedTuple


class Params(NamedTuple):
    output_path: str
    long_edge: int = 320
    samples: int = 16
    subdivision_limit: int = 1


class Result(NamedTuple):
    status: str
    filepath: str | None = None
    message: str | None = None


# @include_begin: _template_backup_attrs_and_assign_multi.py
@contextlib.contextmanager
def _backup_attrs_and_assign_multi(
        *obj_attrs: tuple[object, dict[str, object]],
) -> typing.Generator[None, None, None]:
    yield
# @include_end


def _output_stamp(path: str) -> tuple[int, int] | None:
    """A cancelled render can leave an older thumbnail at the requested path."""
    try:
        info = os.stat(path)
    except FileNotFoundError:
        return None
    return info.st_mtime_ns, info.st_size


def _wait_for_thumbnail(
    path: str, previous: tuple[int, int] | None, stack: contextlib.ExitStack,
) -> Callable[[], dict[str, object] | None]:
    """Keep overrides alive until Blender has finished reading settings and writing the image."""
    import bpy  # pylint: disable=import-error,no-name-in-module

    result: dict[str, object] | None = None

    def check() -> dict[str, object] | None:
        nonlocal result
        if result is None:
            if bpy.app.is_job_running("RENDER"):
                return None
            cleanup.close()
            current = _output_stamp(path)
            if current is None or current == previous:
                result = {"status": "error", "message": "Render cancelled or no new thumbnail was written."}
            else:
                result = {"status": "ok", "filepath": path}
        return result

    # The add-on stops polling if the client disconnects or times out.
    # Also poll on Blender's main thread so the scene is restored in that case.
    def poll() -> float | None:
        return 0.25 if check() is None else None

    bpy.app.timers.register(poll, first_interval=0.25)
    cleanup = stack.pop_all()
    return check


def main(params: Params) -> Result | Callable[[], dict[str, object] | None]:
    import bpy  # pylint: disable=import-error,no-name-in-module

    scene = bpy.context.scene
    rd = scene.render
    use_deferred = not bpy.app.background

    # Validate before touching the scene. Blender silently clamps out-of-range RNA values.
    if not 4 <= params.long_edge <= 65536:
        return Result(status="error", message="long_edge must be between 4 and 65536 pixels.")
    max_samples = 16777216 if rd.engine == "CYCLES" else 2147483647
    if not 1 <= params.samples <= max_samples:
        return Result(status="error", message="samples must be between 1 and {:d}.".format(max_samples))
    if not 0 <= params.subdivision_limit <= 32767:
        return Result(status="error", message="subdivision_limit must be between 0 and 32767.")
    if use_deferred and bpy.app.is_job_running("RENDER"):
        return Result(status="error", message="Another render is in progress.")

    output_path = os.path.join(bpy.app.tempdir, "blender_mcp", os.path.basename(params.output_path))
    previous = _output_stamp(output_path) if use_deferred else None

    # Keep the source aspect ratio, respecting Blender's four-pixel minimum.
    longest = max(rd.resolution_x, rd.resolution_y)
    obj_attrs: list[tuple[object, dict[str, object]]] = [
        (rd, {
            "filepath": output_path,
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

    render_args = ('INVOKE_DEFAULT',) if use_deferred else ()
    with contextlib.ExitStack() as stack:
        stack.enter_context(_backup_attrs_and_assign_multi(*obj_attrs))
        try:
            status = bpy.ops.render.render(*render_args, write_still=True)
        except RuntimeError as ex:
            return Result(status="error", message=str(ex))
        if "CANCELLED" in status:
            return Result(status="error", message="Thumbnail render cancelled.")
        if use_deferred:
            return _wait_for_thumbnail(output_path, previous, stack)

    return Result(status="ok", filepath=output_path)
