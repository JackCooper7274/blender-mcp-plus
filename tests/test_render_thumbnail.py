# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise the three render tools, including their inlined helpers, without a running Blender."""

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
_scene = importlib.import_module("blmcp.tools.render_scene_to_path")
_viewport = importlib.import_module("blmcp.tools.render_viewport_to_path")


class _RenderTest(unittest.TestCase):
    """Run the same inlined Python that the MCP server sends to the add-on."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "blender_mcp" / "test.png"
        self.output.parent.mkdir()
        self.rd = SimpleNamespace(
            filepath="//original", resolution_x=1920, resolution_y=1080, resolution_percentage=50,
            engine="BLENDER_EEVEE", use_simplify=False, simplify_subdivision_render=4,
            is_movie_format=False, use_multiview=False, file_extension=".png",
        )
        self.scene = SimpleNamespace(
            render=self.rd, camera=None,
            cycles=SimpleNamespace(samples=48), eevee=SimpleNamespace(taa_render_samples=64),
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
    def _run(tool: Any = _tool, output_path: str = "test.png", **kwargs: Any) -> Any:
        code = tool.toolcode_format_call(tool._TOOL_CALL, tool.Params(output_path=output_path, **kwargs))
        namespace: dict[str, Any] = {}
        exec(code, namespace)
        return namespace.get("check_is_finished", namespace["result"])


class TestRenderThumbnail(_RenderTest):
    """Test the settings Blender sees during and after a thumbnail render."""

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
            Path(self.rd.filepath).write_bytes(b"preview")
            return {"FINISHED"}

        self.render.side_effect = render
        for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            with self.subTest(engine=engine):
                self.rd.engine = engine
                original = self._state()
                self.assertEqual(self._run(overwrite=True)["status"], "ok")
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
        staged = Path(self.rd.filepath)
        self.assertEqual(staged.parent.parent, self.output.parent)
        self.assertFalse(self.output.exists())
        staged.write_bytes(b"new")
        self.bpy.app.is_job_running.return_value = False
        self.assertEqual(check(), {"status": "ok", "filepath": str(self.output)})
        self.assertEqual(self.output.read_bytes(), b"new")
        self.assertFalse(staged.parent.exists())
        self.assertEqual(self._state(), original)

    def test_cancelled_job_with_old_file_and_no_client(self) -> None:
        """The timer restores overrides without MCP polling and rejects a stale output."""
        self.bpy.app.background = False
        original = self._state()
        self.output.write_bytes(b"old")
        check = self._run(samples=3, overwrite=True)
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


class TestRenderOutput(_RenderTest):
    """File handling is shared by camera, thumbnail and viewport renders."""

    def _write(self, **kwargs: Any) -> set[str]:
        self.assertTrue(kwargs["write_still"])
        Path(self.rd.filepath).write_bytes(b"still")
        return {"FINISHED"}

    def test_directories_and_extensions(self) -> None:
        self.render.side_effect = self._write
        external = self.output.parent.parent / "my renders" / "new" / "test.png"
        for tool, path, expected in (
            (_scene, str(external), external),
            (_tool, "relative/sub", self.output.parent / "relative" / "sub.png"),
            (_scene, "test.png", self.output),
        ):
            with self.subTest(path=path):
                original = self._state()
                self.assertEqual(self._run(tool, path)["filepath"], str(expected))
                self.assertEqual(expected.read_bytes(), b"still")
                self.assertEqual(self._state(), original)
        self.rd.file_extension = ".jpg"
        self.assertTrue(self._run(_scene, "photo.jpeg")["filepath"].endswith("photo.jpeg"))

    def test_blend_relative_path(self) -> None:
        self.bpy.data.filepath = ""
        self.assertEqual(self._run(_scene, "//out/example.png")["status"], "error")
        self.render.assert_not_called()
        folder = self.output.parent.parent / "project"
        self.bpy.data.filepath = str(folder / "example.blend")
        self.bpy.path.abspath.return_value = str(folder / "out" / "example.png")
        self.render.side_effect = self._write
        info = self._run(_scene, "//out/example.png")
        self.assertEqual(info["filepath"], str(folder / "out" / "example.png"))

    def test_invalid_path_and_wrong_format(self) -> None:
        original = self._state()
        self.assertEqual(self._run(_scene, str(self.output.parent))["status"], "error")
        for name in ("", " ", ".", "dir/", "..", "../bad.png", "scene.blend", "preview.jpg", "bad\0.png"):
            with self.subTest(path=name):
                self.assertEqual(self._run(_scene, name)["status"], "error")
        self.rd.is_movie_format = True
        self.assertEqual(self._run(_tool)["status"], "error")
        self.rd.is_movie_format = False
        self.render.assert_not_called()
        self.assertEqual(original, self._state())

    def test_overwrite_is_opt_in_and_needs_a_new_image(self) -> None:
        self.output.write_bytes(b"old")
        self.assertIn("overwrite", self._run(_tool)["message"])
        self.render.assert_not_called()
        self.assertEqual(self._run(_scene, overwrite=True)["status"], "error")
        self.assertEqual(self.output.read_bytes(), b"old")
        self.render.side_effect = self._write
        self.assertEqual(self._run(_scene, overwrite=True)["status"], "ok")
        self.assertEqual(self.output.read_bytes(), b"still")

    def test_late_collision_and_disconnect(self) -> None:
        self.bpy.app.background = False
        check = self._run(_scene)
        self.scene.camera = object()
        staged = Path(self.rd.filepath)
        staged.write_bytes(b"fresh")
        self.output.write_bytes(b"another writer")
        self.assertIsNone(self.bpy.app.timers.register.call_args.args[0]())
        self.assertEqual(check()["status"], "error")
        self.assertEqual(self.output.read_bytes(), b"another writer")
        self.assertFalse(staged.parent.exists())
        self.assertEqual(self.rd.filepath, "//original")
        self.assertIsNone(self.scene.camera)

    def test_cancelled_camera_render_keeps_old_image(self) -> None:
        self.bpy.app.background = False
        self.output.write_bytes(b"old")
        self.render.return_value = {"CANCELLED"}
        self.assertEqual(self._run(_scene, overwrite=True)["status"], "error")
        self.assertEqual(self.rd.filepath, "//original")
        self.render.return_value = {"RUNNING_MODAL"}
        check = self._run(_scene, overwrite=True)
        self.assertEqual(check()["status"], "error")
        self.assertEqual(self.output.read_bytes(), b"old")
        self.assertEqual(self.rd.filepath, "//original")

    def test_viewport_selection_and_failure(self) -> None:
        self.assertIn("render_scene_to_path", self._run(_viewport)["message"])
        self.bpy.app.background = False
        context = self.bpy.context
        region = SimpleNamespace(type="WINDOW")
        views = [
            SimpleNamespace(type="VIEW_3D", width=w, height=100, regions=[region], spaces=SimpleNamespace(
                active=SimpleNamespace(region_quadviews=[], shading=SimpleNamespace(type="SOLID")),
            )) for w in (100, 200)
        ]
        other = SimpleNamespace(type="OUTLINER")
        context.window.screen.areas = [views[0], other, views[1]]
        context.area = views[0]
        op = self.bpy.ops.render.opengl
        op.side_effect = self._write
        for index in (-1, 1, 3):
            self.assertEqual(self._run(_viewport, area_index=index)["status"], "error")
        op.assert_not_called()
        for current, index, expected in ((views[0], None, 0), (other, None, 2), (views[0], 2, 2)):
            context.area = current
            info = self._run(_viewport, area_index=index, overwrite=True)
            self.assertEqual(info["status"], "ok")
            self.assertEqual(info["area_index"], expected)
            context.temp_override.assert_called_with(
                window=context.window, area=context.window.screen.areas[expected], region=region,
            )
            op.assert_called_with(write_still=True, view_context=True)
        op.side_effect = [{"CANCELLED"}, RuntimeError("Unavailable")]
        for _ in range(2):
            self.assertEqual(self._run(_viewport, overwrite=True)["status"], "error")
            self.assertEqual(self.rd.filepath, "//original")
            self.assertEqual(self.output.read_bytes(), b"still")
        self.render.assert_not_called()


if __name__ == "__main__":
    unittest.main()
