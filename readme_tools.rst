#####
Tools
#####

The tools exposed by the MCP server.

..
   Generated from the tool doc-strings by ``make readme_update``.
   Do not edit the listing between the sentinels below by hand.

.. BEGIN TOOL LISTING

``execute_blender_code``
   Execute Python code in the connected Blender instance.

``execute_blender_code_for_cli``
   Execute Python code in a background Blender process.

``get_blendfile_summary_datablocks``
   Return a summary of the blend file: data-block counts, active workspace,
   and render engine.

``get_blendfile_summary_datablocks_for_cli``
   Return a data-block summary by opening *blend_file* in background
   Blender.

``get_blendfile_summary_missing_files``
   Report external file references that are missing from disk (images,
   libraries, fonts, sounds, movie clips, caches, sequences).

``get_blendfile_summary_missing_files_for_cli``
   Report missing file references by opening *blend_file* in background
   Blender.

``get_blendfile_summary_of_linked_libraries``
   Return a tree of directly and indirectly linked library files.

``get_blendfile_summary_of_linked_libraries_for_cli``
   Return linked-library info by opening *blend_file* in background
   Blender.

``get_blendfile_summary_path_info``
   Simple/fast access to the blend file's path, save status, age, and
   backups.

``get_blendfile_summary_path_info_for_cli``
   Return path info by opening *blend_file* in background Blender.

``get_blendfile_summary_usage_guess``
   Guess the primary use-cases of the current blend file (scored 0-100 with
   certainty).

``get_blendfile_summary_usage_guess_for_cli``
   Guess use-cases by opening *blend_file* in background Blender.

``get_object_detail_summary``
   Return a structured summary of the object identified by *name*.

``get_objects_summary``
   Return the scene's collection hierarchy and their objects.

``get_python_api_docs``
   Return the Blender Python API docs for *identifier*, or list modules
   matching a trailing-``*`` discovery pattern.

``get_screenshot_of_area_as_image``
   Take a screenshot of a single Blender area and return it as a PNG image.

``get_screenshot_of_window_as_image``
   Take a screenshot of the entire Blender window and return it as a PNG
   image.

``get_screenshot_of_window_as_json``
   Return a JSON description of the Blender window layout, areas, active
   object, and selection.

``jump_to_tab_by_name``
   Switch the active workspace tab to *name*.

``jump_to_tab_by_space_type``
   Switch to a workspace whose main area matches *space_type*.

``jump_to_view3d_object_by_name``
   Move the 3D viewport to focus on an object by *name*.

``jump_to_view3d_object_data_by_name``
   Move the 3D viewport to the object whose data block matches *name*.

``render_scene_to_path``
   Render a still from the scene camera using the current render settings.

``render_thumbnail_to_path``
   Render a thumbnail using the scene camera and current render engine.

``render_viewport_to_path``
   Render a still from a 3D viewport using its view and shading.

``search_api_docs``
   Full-text search over the bundled Blender Python API reference.

``search_manual_docs``
   Full-text search over the bundled Blender user manual.

.. END TOOL LISTING

Selecting and sizing screenshots
================================

Call ``get_screenshot_of_window_as_json`` to list the current areas. Each
``area_index`` is a zero-based position in the entire list. Refresh the
list after changing the workspace or splitting or joining editors.

For example, if the desired 3D Viewport has index 3, pass the following
arguments to ``get_screenshot_of_area_as_image``.

.. code-block:: json

   {
     "area_index": 3,
     "area_ui_type": "VIEW_3D",
     "crop": [20, 40, 800, 600],
     "max_width": 400
   }

The optional type checks that the indexed editor still has the expected
``ui_type``. With only a type, the tool uses the active matching area
or the largest matching area.

Both area and window screenshots accept ``crop`` as
``[x, y, width, height]`` in original pixels from the bottom left of
the area or window. The example crops an 800 by 600 rectangle, then
scales it to 400 by 300. Omit ``crop`` to capture the whole source.

``max_width`` and ``max_height`` preserve the aspect ratio and never
enlarge the image. A zero or omitted dimension is unrestricted.
``size_limit_in_bytes`` can reduce the dimensions further to fit the
PNG byte budget. Zero uses the default budget. An invalid rectangle
or an impossibly small budget produces an error.

Rendering to an image file
==========================

All three rendering tools accept ``output_path`` and return the actual
absolute path in ``filepath``. Paths refer to the computer running Blender.

- A file name such as ``preview.png`` or a relative path such as
  ``tests/preview.png`` goes under Blender's temporary ``blender_mcp``
  directory. Use an absolute path for a permanent location.
- An absolute path such as ``D:/renders/frame.png`` goes to that location.
- A path such as ``//renders/frame.png`` starts at the saved blend file's
  directory. Save the project before using this form.

Missing directories are created. Use the scene's still image format and
matching extension, or omit the extension to have it added. An existing
file is protected by default. Pass ``overwrite`` as true to replace it
once Blender has written a new image.

Viewport and scene renders
--------------------------

``render_viewport_to_path`` now runs Blender's Viewport Render. For the
previous camera-based behavior use ``render_scene_to_path``, which also
works in background mode.

For example, after checking the area list with
``get_screenshot_of_window_as_json``, render the 3D viewport at index 3
in a saved project with PNG output.

.. code-block:: json

   {
     "output_path": "//renders/detail.png",
     "area_index": 3
   }

The viewport tool returns the selected ``area_index``. When omitted, it
prefers the active single 3D viewport, then the largest single 3D viewport.
Use a Blender window with a single view per area. For Cycles scenes choose
Solid or Material Preview instead of Cycles rendered shading. The view and
shading come from that viewport, while resolution and aspect ratio come
from the scene. To capture the editor UI at its on-screen dimensions use
``get_screenshot_of_area_as_image``.

Thumbnail rendering
-------------------

``render_thumbnail_to_path`` uses the scene camera and current engine.
Only ``output_path`` is required.

.. code-block:: json

   {
     "output_path": "preview.png",
     "long_edge": 640,
     "samples": 8,
     "subdivision_limit": 0
   }

For a 1920 by 1080 scene this renders a 640 by 360 thumbnail. The longer
side defaults to 320 pixels. Blender requires at least 4 pixels per side.
Cycles and EEVEE default to 16 render samples for thumbnails. The temporary
subdivision limit defaults to 1. Set it to 0 to skip subdivision for the
preview. Settings are restored when rendering finishes or is cancelled.

Focusing a 3D viewport
======================

``jump_to_view3d_object_by_name`` takes an object name and
``jump_to_view3d_object_data_by_name`` takes a data-block name. Both
adjust the view center and zoom while keeping the active object,
selection, mode, viewing angle and projection. You can frame another
object while editing a mesh without losing the selected vertices.

Use ``area_index`` from ``get_screenshot_of_window_as_json`` to choose a
specific viewport. Otherwise the tools prefer the active viewport, then
the first usable one. They leave camera views, quad views and locked
view centers alone. Increase ``padding`` above the default of 1.2 for
more space around the target. The minimum is 1.

Set ``allow_edits`` to true to allow unhiding the object and its parent
collections. To switch to Object Mode and select the target, set both
``preserve_mode`` and ``preserve_selection`` to false.
