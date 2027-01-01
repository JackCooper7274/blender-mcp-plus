# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise the thumbnail tool code, including its inlined helpers, without a running Blender."""

__all__ = ()

import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

_MCP_DIR = str(Path(__file__).resolve().parents[1] / "mcp")
if _MCP_DIR not in sys.path:
    sys.path.insert(0, _MCP_DIR)

_tool = importlib.import_module("blmcp.tools.render_thumbnail_to_path")


class TestRenderThumbnail(unittest.TestCase):
    """Test the settings Blender sees during and after a thumbnail render."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "blender_mcp" / "test.png"
        self.output.parent.mkdir()
        self.rd = SimpleNamespace(
            filepath="//original", resolution_x=1920, resolution_y=1080, resolution_percentage=50,
            engine="BLENDER_EEVEE", use_simplify=False, simplify_subdivision_render=4,
        )
        self.scene = SimpleNamespace(
            render=self.rd, cycles=SimpleNamespace(samples=48), eevee=SimpleNamespace(taa_render_samples=64),
        )
        self.bpy = mock.MagicMock()
        self.bpy.context.scene = self.scene
        self.bpy.app.background = True
        self.bpy.app.tempdir = tmp.name
        self.bpy.app.is_job_running.return_value = False
        self.render = self.bpy.ops.render.render
        self.render.return_value = {"FINISHED"}
        modules = mock.patch.dict(sys.modules, {"bpy": self.bpy})
        modules.start()
        self.addCleanup(modules.stop)

    def _state(self) -> tuple[object, ...]:
        return (vars(self.rd).copy(), self.scene.cycles.samples, self.scene.eevee.taa_render_samples)

    @staticmethod
    def _run(**kwargs: int) -> Any:
        # Execute exactly what the MCP server would send to the add-on.
        code = _tool.toolcode_format_call(_tool._TOOL_CALL, _tool.Params(output_path="test.png", **kwargs))
        namespace: dict[str, Any] = {}
        exec(code, namespace)
        return namespace.get("check_is_finished", namespace["result"])

    def test_eevee_defaults(self) -> None:
        """Both EEVEE identifiers use 16 samples, even if the scene has a different value."""
        def render(*, write_still: bool) -> set[str]:
            self.assertTrue(write_still)
            self.assertEqual((self.rd.resolution_x, self.rd.resolution_y), (320, 180))
            self.assertEqual(self.rd.resolution_percentage, 100)
            self.assertTrue(self.rd.use_simplify)
            self.assertEqual(self.rd.simplify_subdivision_render, 1)
            self.assertEqual(self.scene.eevee.taa_render_samples, 16)
            self.assertEqual(self.scene.cycles.samples, 48)
            return {"FINISHED"}

        self.render.side_effect = render
        for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            with self.subTest(engine=engine):
                self.rd.engine = engine
                original = self._state()
                self.assertEqual(self._run()["status"], "ok")
                self.assertEqual(self._state(), original)

    def test_async_cycles(self) -> None:
        """An interactive job reads its settings after the render operator returns."""
        self.bpy.app.background = False
        self.rd.engine = "CYCLES"
        self.rd.resolution_x, self.rd.resolution_y = 1080, 1920
        original = self._state()
        self.render.return_value = {"RUNNING_MODAL"}
        check = self._run(long_edge=640, samples=8, subdivision_limit=0)
        self.bpy.app.is_job_running.return_value = True
        self.assertIsNone(check())
        self.assertEqual((self.rd.resolution_x, self.rd.resolution_y), (360, 640))
        self.assertEqual(self.rd.simplify_subdivision_render, 0)
        self.assertEqual(self.scene.cycles.samples, 8)
        self.assertEqual(self.scene.eevee.taa_render_samples, 64)
        self.assertEqual(self.rd.filepath, str(self.output))
        self.output.write_bytes(b"new")
        self.bpy.app.is_job_running.return_value = False
        self.assertEqual(check(), {"status": "ok", "filepath": str(self.output)})
        self.assertEqual(self._state(), original)

    def test_cancelled_job_with_old_file_and_no_client(self) -> None:
        """The timer restores overrides without MCP polling and rejects a stale output."""
        self.bpy.app.background = False
        original = self._state()
        self.output.write_bytes(b"old")
        check = self._run(samples=3)
        self.assertEqual(self.scene.eevee.taa_render_samples, 3)
        poll = self.bpy.app.timers.register.call_args.args[0]
        self.bpy.app.is_job_running.return_value = True
        self.assertGreater(poll(), 0)
        self.bpy.app.is_job_running.return_value = False
        self.assertIsNone(poll())
        self.assertEqual(self._state(), original)
        self.assertEqual(check()["status"], "error")
        self.assertEqual(self.output.read_bytes(), b"old")

    def test_render_start_failure(self) -> None:
        """Immediate cancellation and exceptions restore all settings, including the output path."""
        self.bpy.app.background = False
        original = self._state()
        self.render.side_effect = [{"CANCELLED"}, RuntimeError("No camera")]
        for _ in range(2):
            self.assertEqual(self._run()["status"], "error")
            self.assertEqual(self._state(), original)
        self.bpy.app.timers.register.assert_not_called()

    def test_invalid_parameters_and_busy_renderer(self) -> None:
        """Reject bad input and overlapping interactive renders before touching the scene."""
        self.bpy.app.background = False
        original = self._state()
        for args in (
            {"long_edge": 3}, {"long_edge": 65537}, {"samples": 0},
            {"subdivision_limit": -1}, {"subdivision_limit": 32768},
        ):
            with self.subTest(args=args):
                self.assertEqual(self._run(**args)["status"], "error")
        self.bpy.app.is_job_running.return_value = True
        self.assertEqual(self._run()["status"], "error")
        self.assertEqual(self._state(), original)
        self.render.assert_not_called()


if __name__ == "__main__":
    unittest.main()
