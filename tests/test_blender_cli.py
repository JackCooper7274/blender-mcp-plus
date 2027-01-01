# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Test background Blender discovery and launch without requiring an installation."""

__all__ = ()

import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_MCP_DIR = str(Path(__file__).resolve().parents[1] / "mcp")
if _MCP_DIR not in sys.path:
    sys.path.insert(0, _MCP_DIR)

blmcp = importlib.import_module("blmcp")
cli = importlib.import_module("blmcp.tools_helpers.blender_cli")
_BINARY = "blender.exe" if sys.platform == "win32" else "blender"


def _executable(path: Path) -> str:
    """Create a stand-in executable for path checks only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o755)
    return str(path)


class TestBlenderCLI(unittest.TestCase):
    """Keep discovery independent of the user's Blender versions and environment."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = mock.patch.dict(os.environ, {
            "BLENDER_PATH": "", "BLENDER_MCP_HOST": "localhost", "BLENDER_MCP_PORT": "9876",
            "PATH": str(self.root / "bin"),
        })
        env.start()
        self.addCleanup(env.stop)

    def test_server_option_overrides_environment(self) -> None:
        """A missing server override leaves the environment setting usable."""
        configured = _executable(self.root / "configured" / _BINARY)
        explicit = _executable(self.root / "chosen version" / _BINARY)
        os.environ["BLENDER_PATH"] = configured
        with (
            mock.patch.object(blmcp, "FastMCP"),
            mock.patch.object(blmcp.pkgutil, "iter_modules", return_value=[]),
            mock.patch.object(sys, "argv", ["blmcp", "--blender-path", explicit]),
        ):
            blmcp.main()
            self.assertEqual(cli._get_blender_path(), explicit)
            sys.argv[-1] = str(self.root / "missing" / _BINARY)
            os.environ["BLENDER_PATH"] = configured
            with self.assertLogs("blmcp", level="WARNING"):
                blmcp.main()
            self.assertEqual(cli._get_blender_path(), configured)

    def test_environment_connected_and_path_precedence(self) -> None:
        """The connected binary is re-evaluated for every call."""
        configured = _executable(self.root / "configured" / _BINARY)
        connected = _executable(self.root / "connected" / _BINARY)
        on_path = _executable(self.root / "bin" / _BINARY)
        os.environ["BLENDER_PATH"] = configured
        self.assertEqual(cli._get_blender_path(connected), configured)
        os.environ["BLENDER_PATH"] = str(self.root / "missing" / _BINARY)
        with self.assertLogs(cli.__name__, level="WARNING"):
            self.assertEqual(cli._get_blender_path(connected), connected)
        del os.environ["BLENDER_PATH"]
        with mock.patch.object(cli, "_standard_installations", side_effect=AssertionError):
            for invalid in ("", _BINARY, str(self.root / _BINARY), sys.executable, None):
                self.assertEqual(cli._get_blender_path(invalid), on_path)
            os.environ["BLENDER_MCP_HOST"] = "remote.example"
            self.assertEqual(cli._get_blender_path(connected), on_path)

    def test_windows_installation_versions(self) -> None:
        """Check numeric ordering, incomplete installs and reduced stdio environments."""
        base = self.root / "Program Files" / "Blender Foundation"
        _executable(base / "Blender 5.9" / "blender.exe")
        expected = _executable(base / "Blender 5.10 LTS" / "blender.exe")
        (base / "Blender 6.0").mkdir()
        _executable(base / "Blender extra" / "blender.exe")
        with (
            mock.patch.dict(os.environ, {"SystemDrive": str(self.root)}, clear=True),
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.object(cli.shutil, "which", return_value=None),
        ):
            self.assertEqual(cli._get_blender_path(), expected)
            custom = self.root / "Other Program Files"
            expected = _executable(custom / "Blender Foundation" / "Blender 5.3" / "blender.exe")
            os.environ["ProgramFiles"] = str(custom)
            self.assertEqual(cli._get_blender_path(), expected)

    def test_no_executable(self) -> None:
        """Fail before attempting to launch a process and explain both overrides."""
        with (
            mock.patch.object(cli.shutil, "which", return_value=None),
            mock.patch.object(cli, "_standard_installations", return_value=[]),
            self.assertRaisesRegex(RuntimeError, "--blender-path.*BLENDER_PATH"),
        ):
            cli._get_blender_path()

    def test_disconnected_launch(self) -> None:
        """Use the on-disk file and keep the MCP input stream private."""
        binary = _executable(self.root / "bin" / _BINARY)
        with (
            mock.patch.object(cli, "send_code", side_effect=ConnectionError) as send,
            mock.patch.object(cli.subprocess, "run") as run,
        ):
            run.return_value.stdout = 'Blender\n__BLMCP_RESULT__{"ok": true}\n'
            self.assertEqual(cli.run_blender_cli("sample.blend", ""), {"ok": True})
        send.assert_called_once()
        self.assertEqual(run.call_args.args[0][:3], [binary, "--background", "sample.blend"])
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_dirty_file_uses_one_state_query_and_cleans_up_on_timeout(self) -> None:
        """Save only a numbered copy and remove it even when the launch fails."""
        original = self.root / "sample.blend"
        original.write_bytes(b"original")
        copy = self.root / "sample_mcp_0001.blend"
        binary = _executable(self.root / "connected" / _BINARY)

        def respond(code: str, strict_json: bool) -> dict[str, object]:
            self.assertTrue(strict_json)
            if "save_as_mainfile" in code:
                self.assertIn(repr(str(copy)), code)
                self.assertIn("copy=True", code)
                copy.touch()
                return {"status": "ok"}
            self.assertIn("bpy.app.binary_path", code)
            state = {"is_dirty": True, "filepath": str(original), "binary_path": binary}
            return {"status": "ok", "result": state}

        with (
            mock.patch.object(cli, "send_code", side_effect=respond) as send,
            mock.patch.object(cli.subprocess, "run", side_effect=subprocess.TimeoutExpired("blender", 1)) as run,
            self.assertRaisesRegex(RuntimeError, "timed out"),
        ):
            cli.run_blender_cli(str(original), "", timeout=1)
        self.assertEqual(send.call_count, 2)
        self.assertEqual(run.call_args.args[0][:3], [binary, "--background", str(copy)])
        self.assertEqual(original.read_bytes(), b"original")
        self.assertFalse(copy.exists())


if __name__ == "__main__":
    unittest.main()
