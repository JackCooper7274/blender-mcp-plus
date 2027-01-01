# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Output handling shared by the inlined scene, thumbnail and viewport tools."""

__all__ = (
    "Result",
    "render_to_path",
)

import contextlib
import os
import tempfile
from collections.abc import Callable
from typing import Any, NamedTuple


class Result(NamedTuple):
    status: str
    filepath: str | None = None
    message: str | None = None
    area_index: int | None = None


def _destination(path: str, overwrite: bool) -> str:
    import bpy  # pylint: disable=import-error,no-name-in-module

    rd = bpy.context.scene.render
    if rd.is_movie_format:
        raise ValueError("Choose a still image format in Output Properties before rendering.")
    if rd.use_multiview and rd.image_settings.views_format == 'INDIVIDUAL':
        raise ValueError("Choose a single output image instead of individual multi-view files.")
    # On Windows basename("//out/name.png") treats both parts as a UNC drive.
    # Blender reserves a leading pair of forward slashes for blend-relative paths.
    if "\0" in path or path.replace("\\", "/").split("/")[-1].strip() in {"", ".", ".."}:
        raise ValueError("output_path must include an image file name.")
    if path.startswith("//"):
        if not bpy.data.filepath:
            raise ValueError("Save the blend file before using //, or provide an absolute path.")
        path = bpy.path.abspath(path)
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        if os.path.splitdrive(path)[0] or ".." in path.replace("\\", "/").split("/"):
            raise ValueError("Use an absolute path or a path inside the MCP temporary directory.")
        path = os.path.join(bpy.app.tempdir, "blender_mcp", path)
    path = os.path.abspath(path)
    if os.path.isdir(path):
        raise ValueError("output_path is a directory. Include the image file name.")

    # The staged image always uses Blender's native extension. Keep the user's
    # spelling at the destination, but never give an image a misleading suffix.
    extension = rd.file_extension.lower()
    suffix = os.path.splitext(path)[1].lower()
    aliases = {".jpeg": ".jpg", ".tif": ".tiff"}
    if not suffix:
        path += extension
    elif aliases.get(suffix, suffix) != aliases.get(extension, extension):
        raise ValueError("Use the current scene's image extension ({:s}) or omit it.".format(extension))

    if os.path.lexists(path):
        if not overwrite:
            raise ValueError("Output already exists. Set overwrite=True to replace it: " + path)
        if os.path.islink(path) or not os.path.isfile(path):
            raise ValueError("Only a regular image file can be replaced: " + path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def _publish(staged: str, destination: str, overwrite: bool) -> Result:
    """Publish a fresh file only, without clobbering a file created during the render."""
    try:
        if not os.path.isfile(staged) or not os.path.getsize(staged):
            return Result("error", message="Render cancelled or no new image was written.")
        if overwrite:
            os.replace(staged, destination)
        elif os.name == "nt":
            # On Windows rename fails if the destination already exists.
            os.rename(staged, destination)
        else:
            # On POSIX rename would overwrite. Cleanup removes the staged link.
            os.link(staged, destination)
    except OSError as ex:
        return Result("error", message=str(ex))
    return Result("ok", filepath=destination)


def _wait_for_render(
        staged: str, destination: str, overwrite: bool, stack: contextlib.ExitStack,
) -> Callable[[], dict[str, object] | None]:
    """Keep the output and scene overrides alive until Blender finishes."""
    import bpy  # pylint: disable=import-error,no-name-in-module

    result: dict[str, object] | None = None

    def check() -> dict[str, object] | None:
        nonlocal result
        if result is None:
            if bpy.app.is_job_running("RENDER"):
                return None
            with cleanup:
                image = _publish(staged, destination, overwrite)
                result = {k: v for k, v in image._asdict().items() if v is not None}
        return result

    # The add-on stops polling when the client disconnects or times out.
    def poll() -> float | None:
        return 0.25 if check() is None else None

    bpy.app.timers.register(poll, first_interval=0.25)
    cleanup = stack.pop_all()
    return check


def render_to_path(
        output_path: str, overwrite: bool, *,
        settings: contextlib.AbstractContextManager[None] | None = None,
        viewport: tuple[Any, Any] | None = None,
) -> Result | Callable[[], dict[str, object] | None]:
    """Write a still using the scene camera or an explicitly resolved 3D view."""
    import bpy  # pylint: disable=import-error,no-name-in-module

    if not bpy.app.background and bpy.app.is_job_running("RENDER"):
        return Result("error", message="Another render is in progress.")

    context = bpy.context
    rd = context.scene.render
    try:
        destination = _destination(output_path, overwrite)
        with contextlib.ExitStack() as stack:
            # Stage beside the destination to allow same-filesystem publication.
            folder = stack.enter_context(tempfile.TemporaryDirectory(
                prefix=".blmcp-", dir=os.path.dirname(destination),
            ))
            staged = os.path.join(folder, "render" + rd.file_extension)
            if settings is not None:
                stack.enter_context(settings)
            stack.callback(setattr, rd, "filepath", rd.filepath)
            rd.filepath = staged
            if rd.filepath != staged:
                return Result("error", message="Blender could not set the render path. Try a shorter directory.")

            # Blender may assign the first camera even when the scene had none selected.
            if context.scene.camera is None:
                stack.callback(setattr, context.scene, "camera", None)
            if viewport is not None:
                area, region = viewport
                with context.temp_override(window=context.window, area=area, region=region):
                    status = bpy.ops.render.opengl(write_still=True, view_context=True)
            else:
                args = () if bpy.app.background else ('INVOKE_DEFAULT',)
                status = bpy.ops.render.render(*args, write_still=True)
            if "CANCELLED" in status:
                return Result("error", message="Render cancelled.")
            if viewport is None and not bpy.app.background:
                return _wait_for_render(staged, destination, overwrite, stack)
            return _publish(staged, destination, overwrite)
    except (OSError, RuntimeError, ValueError) as ex:
        return Result("error", message=str(ex))
