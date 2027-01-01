# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Run tool-code via ``blender --background``.
"""

__all__ = (
    "run_blender_cli",
    "synced_blend_for_cli",
)

import contextlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Generator
from pathlib import Path

from blmcp.tools_helpers.connection import get_connection_params, send_code

_log = logging.getLogger(__name__)

_RESULT_PREFIX = "__BLMCP_RESULT__"
_ERROR_PREFIX = "__BLMCP_ERROR__"
_CLI_TIMEOUT = 120.0
_MAX_NUMBERED_PATHS = 10000


def _windows_installations() -> Generator[Path, None, None]:
    # Some stdio clients forward SystemDrive but omit ProgramFiles.
    roots = {
        Path(value) / "Blender Foundation"
        for key in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)")
        if (value := os.environ.get(key))
    }
    if not roots:
        roots.add(Path(os.environ.get("SystemDrive", "C:") + "/Program Files/Blender Foundation"))

    versions: dict[Path, tuple[int, ...]] = {}
    for root in roots:
        for folder in root.glob("Blender *"):
            match = re.fullmatch(r"Blender (\d+(?:\.\d+)+)(?: LTS)?", folder.name, re.IGNORECASE)
            if match:
                versions[folder] = tuple(map(int, match[1].split(".")))

    for folder in sorted(versions, key=versions.__getitem__, reverse=True):
        yield folder / "blender.exe"
    for root in roots:
        yield root / "Blender" / "blender.exe"


def _standard_installations() -> Generator[Path, None, None]:
    if sys.platform == "win32":
        yield from _windows_installations()
    elif sys.platform == "darwin":
        yield Path("/Applications/Blender.app/Contents/MacOS/Blender")
        yield Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"
    else:
        for directory in ("/usr/bin", "/usr/local/bin", "/opt/blender", "/snap/bin"):
            yield Path(directory) / "blender"


def _get_blender_path(binary_path: object = None) -> str:
    """Resolve the local executable for this request without caching a running instance."""
    configured = os.environ.get("BLENDER_PATH")
    if configured:
        path = shutil.which(os.path.expanduser(configured))
        if path:
            return path
        _log.warning("Ignoring unavailable BLENDER_PATH %r. Trying automatic detection.", configured)

    # A remote instance's path belongs to a different machine. Never run
    # a command name, relative path or UNC path supplied over the socket.
    host, _port = get_connection_params()
    name = "blender.exe" if sys.platform == "win32" else "blender"
    if isinstance(binary_path, str) and host.lower() in {"localhost", "127.0.0.1", "::1"}:
        candidate = Path(binary_path)
        if (
            candidate.is_absolute() and not candidate.drive.startswith("\\\\") and
            candidate.name.lower() == name and candidate.is_file() and os.access(candidate, os.X_OK)
        ):
            return str(candidate)

    path = shutil.which(name)
    if path:
        return path
    for candidate in _standard_installations():
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise RuntimeError(
        "Blender executable not found. Checked the connected Blender, PATH and standard installation directories. "
        "Pass --blender-path to the MCP server or set BLENDER_PATH to the full path of the Blender executable."
    )


def _get_blender_state() -> dict[str, object]:
    """Query the executable and the open file together, if Blender is running."""
    try:
        response = send_code(
            "import bpy\n"
            "result = {'binary_path': bpy.app.binary_path, "
            "'is_dirty': bpy.data.is_dirty, 'filepath': bpy.data.filepath}\n",
            strict_json=True,
        )
    except ConnectionError:
        return {}

    if response.get("status") != "ok":
        raise RuntimeError(str(response.get("message", "Unknown error")))
    result = response["result"]
    assert isinstance(result, dict)
    return result


def run_blender_cli(
    blend_file: str,
    code: str,
    timeout: float = _CLI_TIMEOUT,
) -> dict[str, object]:
    """
    Run Python code inside ``blender --background``.

    *blend_file* is the path to the ``.blend`` file to open.
    *code* is executed via ``exec()`` and should assign to ``result``.

    Returns the JSON-de-serialized ``result`` value.
    """
    state = _get_blender_state()
    blender = _get_blender_path(state.get("binary_path"))

    wrapper = (
        "import json\n"
        "try:\n"
        "    _ns = {{'result': {{}}}}\n"
        "    exec({!r}, _ns)\n"
        "    _result = _ns['result']\n"
        "    if not isinstance(_result, dict):\n"
        "        raise TypeError(\n"
        "            'The `result` variable must be a dict, not ' +\n"
        "            type(_result).__name__ +\n"
        "            '. Wrap your return value: `result = {{\"key\": value}}`')\n"
        # This only executes arbitrary (LLM-generated) code, not regular tools,
        # so use `default=repr` (equivalent to `strict_json=False`).
        '    print("{:s}" + json.dumps(_result, default=repr))\n'
        "except Exception as ex:\n"
        '    print("{:s}" + json.dumps(str(ex)))\n'
    ).format(code, _RESULT_PREFIX, _ERROR_PREFIX)

    try:
        with synced_blend_for_cli(blend_file, state) as synced_path:
            proc = subprocess.run(
                [blender, "--background", synced_path, "--python-expr", wrapper],
                # The MCP server owns stdin. A child reading it can block on the stdio transport.
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
    except subprocess.TimeoutExpired as ex:
        raise RuntimeError("Blender CLI timed out after {:.0f}s".format(timeout)) from ex
    except FileNotFoundError as ex:
        raise RuntimeError(
            "Blender executable not found at '{:s}'. "
            "Set the BLENDER_PATH environment variable to the correct path.".format(blender)
        ) from ex

    for line in proc.stdout.splitlines():
        if line.startswith(_RESULT_PREFIX):
            result = json.loads(line[len(_RESULT_PREFIX):])
            if not isinstance(result, dict):
                raise TypeError("Expected dict from Blender CLI, got {!r}".format(type(result)))
            return result
        if line.startswith(_ERROR_PREFIX):
            raise RuntimeError("Blender error: {:s}".format(json.loads(line[len(_ERROR_PREFIX):])))

    raise RuntimeError(
        "No result marker in Blender output.\nstdout: {:s}\nstderr: {:s}".format(proc.stdout, proc.stderr)
    )


def _numbered_blend_path(filepath: str) -> str:
    """
    Return an unused path like ``/path/to/file_mcp_0001.blend``.
    """
    base, ext = os.path.splitext(filepath)
    for i in range(1, _MAX_NUMBERED_PATHS):
        candidate = "{:s}_mcp_{:04d}{:s}".format(base, i, ext)
        if not os.path.exists(candidate):
            return candidate
    raise RuntimeError("Could not find an unused numbered path for '{:s}'".format(filepath))


@contextlib.contextmanager
def synced_blend_for_cli(
    blend_file: str, state: dict[str, object] | None = None,
) -> Generator[str, None, None]:
    """
    Context manager that ensures *blend_file* reflects unsaved changes.

    When a running Blender instance has the same file open with unsaved
    modifications, a numbered copy is saved and yielded. The copy is
    deleted on exit. When no instance is reachable or the file is clean,
    *blend_file* is yielded unchanged.
    """
    if state is None:
        state = _get_blender_state()
    temp_path: str | None = None
    try:
        is_dirty = state.get("is_dirty", False)
        blender_filepath = str(state.get("filepath", ""))

        # Compare normalized paths to see if this is the same file.
        if (
            not blender_filepath
            or os.path.realpath(blend_file) != os.path.realpath(blender_filepath)
        ):
            yield blend_file
            return

        if not is_dirty:
            yield blend_file
            return

        # Dirty file, save a numbered copy.
        temp_path = _numbered_blend_path(blend_file)
        save_response = send_code(
            "import bpy\n"
            "bpy.ops.wm.save_as_mainfile(filepath={!r}, copy=True)\n".format(temp_path),
            strict_json=True,
        )
        if save_response.get("status") != "ok":
            raise RuntimeError(str(save_response.get("message", "Unknown error")))
        yield temp_path
    finally:
        if temp_path is not None:
            try:
                os.remove(temp_path)
            except OSError as ex:
                _log.warning("Failed to remove temporary file '{:s}': {:s}".format(temp_path, str(ex)))
