# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Checks that the MCP server exposes the expected tool listing.
"""

__all__ = ()

import asyncio
import os
import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Root of the repository.
_REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Complete expected tool listing.
# When a tool is added, changed, or removed this must be updated.
# Run with `--update` to regenerate from a live server query.

# BEGIN: EXPECTED_TOOLS
EXPECTED_TOOLS = [
    {
        "name": "execute_blender_code",
        "description": "\n"
        "Execute Python code in the connected Blender instance.\n"
        "\n"
        "The code runs in Blender's Python environment with full access to ``bpy``.\n"
        "To return data, assign a JSON-serialisable dict to a variable named ``result``.\n"
        "Deferred completion via ``check_is_finished`` is only supported by the\n"
        "interactive addon server, and is rejected in background mode.\n",
        "inputSchema": {
            "properties": {
                "code": {
                    "title": "Code",
                    "type": "string"
                }
            },
            "required": [
                "code"
            ],
            "title": "execute_blender_codeArguments",
            "type": "object"
        }
    },
    {
        "name": "execute_blender_code_for_cli",
        "description": "\n"
        "Execute Python code in a background Blender process.\n"
        "\n"
        "Opens *blend_file* with ``blender --background`` and runs *code*.\n"
        "Assign a dict to ``result`` to return data.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                },
                "code": {
                    "title": "Code",
                    "type": "string"
                }
            },
            "required": [
                "blend_file",
                "code"
            ],
            "title": "execute_blender_code_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_datablocks",
        "description": "\n"
        "Return a summary of the blend file: data-block counts, active workspace, and render engine.\n",
        "inputSchema": {
            "properties": {},
            "title": "get_blendfile_summary_datablocksArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_datablocks_for_cli",
        "description": "\n"
        "Return a data-block summary by opening *blend_file* in background Blender.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                }
            },
            "required": [
                "blend_file"
            ],
            "title": "get_blendfile_summary_datablocks_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_missing_files",
        "description": "\n"
        "Report external file references that are missing from disk\n"
        "(images, libraries, fonts, sounds, movie clips, caches, sequences).\n",
        "inputSchema": {
            "properties": {},
            "title": "get_blendfile_summary_missing_filesArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_missing_files_for_cli",
        "description": "\n"
        "Report missing file references by opening *blend_file* in background Blender.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                }
            },
            "required": [
                "blend_file"
            ],
            "title": "get_blendfile_summary_missing_files_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_of_linked_libraries",
        "description": "\n"
        "Return a tree of directly and indirectly linked library files.\n",
        "inputSchema": {
            "properties": {},
            "title": "get_blendfile_summary_of_linked_librariesArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_of_linked_libraries_for_cli",
        "description": "\n"
        "Return linked-library info by opening *blend_file* in background Blender.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                }
            },
            "required": [
                "blend_file"
            ],
            "title": "get_blendfile_summary_of_linked_libraries_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_path_info",
        "description": "\n"
        "Simple/fast access to the blend file's path, save status, age, and backups.\n",
        "inputSchema": {
            "properties": {},
            "title": "get_blendfile_summary_path_infoArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_path_info_for_cli",
        "description": "\n"
        "Return path info by opening *blend_file* in background Blender.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                }
            },
            "required": [
                "blend_file"
            ],
            "title": "get_blendfile_summary_path_info_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_usage_guess",
        "description": "\n"
        "Guess the primary use-cases of the current blend file (scored 0-100 with certainty).\n",
        "inputSchema": {
            "properties": {},
            "title": "get_blendfile_summary_usage_guessArguments",
            "type": "object"
        }
    },
    {
        "name": "get_blendfile_summary_usage_guess_for_cli",
        "description": "\n"
        "Guess use-cases by opening *blend_file* in background Blender.\n",
        "inputSchema": {
            "properties": {
                "blend_file": {
                    "title": "Blend File",
                    "type": "string"
                }
            },
            "required": [
                "blend_file"
            ],
            "title": "get_blendfile_summary_usage_guess_for_cliArguments",
            "type": "object"
        }
    },
    {
        "name": "get_object_detail_summary",
        "description": "\n"
        "Return a structured summary of the object identified by *name*.\n"
        "\n"
        "Includes type, transforms, parent, children, modifiers, constraints,\n"
        "materials, visibility, data-block name, and collections.\n",
        "inputSchema": {
            "properties": {
                "name": {
                    "title": "Name",
                    "type": "string"
                }
            },
            "required": [
                "name"
            ],
            "title": "get_object_detail_summaryArguments",
            "type": "object"
        }
    },
    {
        "name": "get_objects_summary",
        "description": "\n"
        "Return the scene's collection hierarchy and their objects.\n"
        "\n"
        "Each collection lists its objects (name, type, parent, data name,\n"
        "selection, visibility) and nested child collections.\n",
        "inputSchema": {
            "properties": {},
            "title": "get_objects_summaryArguments",
            "type": "object"
        }
    },
    {
        "name": "get_python_api_docs",
        "description": "\n"
        "Return the Blender Python API docs for *identifier*, or list\n"
        "modules matching a trailing-``*`` discovery pattern.\n"
        "\n"
        "*identifier* should be a fully-qualified Python name (e.g.\n"
        "``bpy.app`` or ``bpy.types.Scene.frame_current``).\n"
        "The trailing-``*`` forms are supported as discovery entry-points:\n"
        "\n"
        "- ``*`` enumerates the top-level modules (``bpy``, ``bmesh``,\n"
        "  ``mathutils``, ``gpu``, ...).\n"
        "- ``X.*`` enumerates the direct-child identifiers under the\n"
        "  *X* namespace (``bpy.*`` -> ``bpy.app``, ``bpy.context``, ...).\n"
        "\n"
        "Both return a ``namespace`` response even when ``X.rst`` would\n"
        "otherwise resolve to ``exact``; the ``.*`` form lets an agent\n"
        "force the child listing.\n"
        "\n"
        "The response always carries ``kind``, ``found``, and ``identifier``.\n"
        "The remaining keys depend on ``kind``:\n"
        "\n"
        "- ``\"exact\"`` (``found=True``): ``<identifier>.rst`` was read.\n"
        "  Extra keys: ``content`` (RST text), ``examples``. When the\n"
        "  file exceeds 32 KB, ``content`` is replaced with a dot-point\n"
        "  summary of the module or class members (prefixed by a\n"
        "  header noting the truncation) and ``examples`` is empty -\n"
        "  re-query individual members for their rendered blocks.\n"
        "- ``\"namespace\"`` (``found=True``):\n"
        "  no ``<identifier>.rst`` but ``<identifier>.<child>.rst`` siblings exist.\n"
        "  Extra key: ``submodules`` (list of child identifiers).\n"
        "- ``\"definition\"`` (``found=True``):\n"
        "  *identifier* is defined inside a parent RST\n"
        "  (e.g. ``bpy.props.IntProperty`` lives in ``bpy.props.rst``).\n"
        "  Extra keys: ``content`` (rendered block), ``examples``.\n"
        "- ``\"partial\"`` (``found=False``):\n"
        "  the parent RST was located but the trailing component isn't defined in it.\n"
        "  Extra keys:\n"
        "  - ``parent`` the identifier whose RST was loaded.\n"
        "  - ``available`` members of the parent module or class.\n"
        "  - ``submodules`` sibling identifiers ``<parent>.<child>`` with their own RSTs,\n"
        "    filtered to those whose last component contains every character of the missing tail.\n"
        "\n"
        "  For a toctree landing page like ``bpy.types`` ``available`` is empty and ``submodules``\n"
        "  is the near-miss list; for a self-contained module like ``bpy.props`` it's the reverse.\n"
        "- ``\"suggestions\"`` (``found=False``):\n"
        "  no direct match, but *identifier* appears as a component of other files.\n"
        "  Extra key: ``suggestions`` (list of full identifiers).\n"
        "- ``\"missing\"`` (``found=False``): nothing matched.\n"
        "\n"
        "``examples`` (present on the ``exact`` and ``definition`` kinds)\n"
        "is a list of ``{path, content}`` entries referenced from this documentation.\n",
        "inputSchema": {
            "properties": {
                "identifier": {
                    "title": "Identifier",
                    "type": "string"
                }
            },
            "required": [
                "identifier"
            ],
            "title": "get_python_api_docsArguments",
            "type": "object"
        }
    },
    {
        "name": "get_screenshot_of_area_as_image",
        "description": "\n"
        "Take a screenshot of a single Blender area and return it as a PNG image.\n"
        "\n"
        "Read the current layout with ``get_screenshot_of_window_as_json``.\n"
        "Pass the zero-based *area_index* or the area's ``ui_type`` as\n"
        "*area_ui_type*. If both are given they must match. Type alone prefers\n"
        "the active matching area, then the largest. Use ``TIMELINE`` for the Timeline.\n"
        "\n"
        "Optional *crop* is [x, y, width, height] in original pixels from the\n"
        "bottom left of the area. After cropping, *max_width* and *max_height*\n"
        "bound the PNG in pixels, preserving aspect ratio without enlarging it.\n"
        "Zero leaves that dimension unrestricted. *size_limit_in_bytes* may\n"
        "shrink the image further. Zero uses the default MCP byte budget.\n",
        "inputSchema": {
            "properties": {
                "area_ui_type": {
                    "anyOf": [
                        {
                            "enum": [
                                "VIEW_3D",
                                "IMAGE_EDITOR",
                                "UV",
                                "ShaderNodeTree",
                                "CompositorNodeTree",
                                "GeometryNodeTree",
                                "TextureNodeTree",
                                "SEQUENCE_EDITOR",
                                "CLIP_EDITOR",
                                "DOPESHEET_EDITOR",
                                "TIMELINE",
                                "GRAPH_EDITOR",
                                "NLA_EDITOR",
                                "TEXT_EDITOR",
                                "CONSOLE",
                                "INFO",
                                "TOPBAR",
                                "STATUSBAR",
                                "OUTLINER",
                                "PROPERTIES",
                                "FILE_BROWSER",
                                "SPREADSHEET",
                                "PREFERENCES"
                            ],
                            "type": "string"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Area Ui Type"
                },
                "size_limit_in_bytes": {
                    "default": 0,
                    "title": "Size Limit In Bytes",
                    "type": "integer"
                },
                "area_index": {
                    "anyOf": [
                        {
                            "type": "integer"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Area Index"
                },
                "max_width": {
                    "default": 0,
                    "title": "Max Width",
                    "type": "integer"
                },
                "max_height": {
                    "default": 0,
                    "title": "Max Height",
                    "type": "integer"
                },
                "crop": {
                    "anyOf": [
                        {
                            "items": {
                                "type": "integer"
                            },
                            "type": "array"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Crop"
                }
            },
            "title": "get_screenshot_of_area_as_imageArguments",
            "type": "object"
        }
    },
    {
        "name": "get_screenshot_of_window_as_image",
        "description": "\n"
        "Take a screenshot of the entire Blender window and return it as a PNG image.\n"
        "\n"
        "Optional *crop* is [x, y, width, height] in original pixels from the\n"
        "bottom left of the window. After cropping, *max_width* and *max_height*\n"
        "bound the PNG in pixels, preserving aspect ratio without enlarging it.\n"
        "Zero leaves that dimension unrestricted. *size_limit_in_bytes* may\n"
        "shrink the image further. Zero uses the default MCP byte budget.\n",
        "inputSchema": {
            "properties": {
                "size_limit_in_bytes": {
                    "default": 0,
                    "title": "Size Limit In Bytes",
                    "type": "integer"
                },
                "max_width": {
                    "default": 0,
                    "title": "Max Width",
                    "type": "integer"
                },
                "max_height": {
                    "default": 0,
                    "title": "Max Height",
                    "type": "integer"
                },
                "crop": {
                    "anyOf": [
                        {
                            "items": {
                                "type": "integer"
                            },
                            "type": "array"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Crop"
                }
            },
            "title": "get_screenshot_of_window_as_imageArguments",
            "type": "object"
        }
    },
    {
        "name": "get_screenshot_of_window_as_json",
        "description": "\n"
        "Return a JSON description of the Blender window layout, areas, active object, and selection.\n"
        "\n"
        "Each area has a zero-based ``area_index`` for ``get_screenshot_of_area_as_image``.\n"
        "Refresh the indices after changing the layout. Coordinates are in pixels\n"
        "from the bottom left of the window.\n",
        "inputSchema": {
            "properties": {},
            "title": "get_screenshot_of_window_as_jsonArguments",
            "type": "object"
        }
    },
    {
        "name": "jump_to_tab_by_name",
        "description": "\n"
        "Switch the active workspace tab to *name*.\n",
        "inputSchema": {
            "properties": {
                "name": {
                    "title": "Name",
                    "type": "string"
                }
            },
            "required": [
                "name"
            ],
            "title": "jump_to_tab_by_nameArguments",
            "type": "object"
        }
    },
    {
        "name": "jump_to_tab_by_space_type",
        "description": "\n"
        "Switch to a workspace whose main area matches *space_type*.\n"
        "\n"
        "If *allow_edits* is True and no matching workspace exists, a new one\n"
        "is created by duplicating the current workspace.\n",
        "inputSchema": {
            "properties": {
                "space_type": {
                    "title": "Space Type",
                    "type": "string"
                },
                "allow_edits": {
                    "default": False,
                    "title": "Allow Edits",
                    "type": "boolean"
                }
            },
            "required": [
                "space_type"
            ],
            "title": "jump_to_tab_by_space_typeArguments",
            "type": "object"
        }
    },
    {
        "name": "jump_to_view3d_object_by_name",
        "description": "\n"
        "Move the 3D viewport to focus on an object by *name*.\n"
        "\n"
        "By default keep the active object, selection, mode and view orientation.\n"
        "Pass *area_index* from ``get_screenshot_of_window_as_json`` to target one\n"
        "3D viewport. Camera views and locked view centers are protected.\n"
        "*padding* is a framing factor of at least 1. Larger values leave more space.\n"
        "*allow_edits* permits revealing a hidden object and its collections.\n"
        "Set *preserve_selection* to False to select the target. Outside Object\n"
        "Mode this also requires *preserve_mode* to be False to exit the current mode.\n",
        "inputSchema": {
            "properties": {
                "name": {
                    "title": "Name",
                    "type": "string"
                },
                "allow_edits": {
                    "default": False,
                    "title": "Allow Edits",
                    "type": "boolean"
                },
                "preserve_selection": {
                    "default": True,
                    "title": "Preserve Selection",
                    "type": "boolean"
                },
                "preserve_mode": {
                    "default": True,
                    "title": "Preserve Mode",
                    "type": "boolean"
                },
                "padding": {
                    "default": 1.2,
                    "title": "Padding",
                    "type": "number"
                },
                "area_index": {
                    "anyOf": [
                        {
                            "type": "integer"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Area Index"
                }
            },
            "required": [
                "name"
            ],
            "title": "jump_to_view3d_object_by_nameArguments",
            "type": "object"
        }
    },
    {
        "name": "jump_to_view3d_object_data_by_name",
        "description": "\n"
        "Move the 3D viewport to the object whose data block matches *name*.\n"
        "\n"
        "By default keep the active object, selection, mode and view orientation.\n"
        "Pass *area_index* from ``get_screenshot_of_window_as_json`` to target one\n"
        "3D viewport. Camera views and locked view centers are protected.\n"
        "*padding* is a framing factor of at least 1. Larger values leave more space.\n"
        "*allow_edits* permits revealing a hidden object and its collections.\n"
        "Set *preserve_selection* to False to select the target. Outside Object\n"
        "Mode this also requires *preserve_mode* to be False to exit the current mode.\n",
        "inputSchema": {
            "properties": {
                "name": {
                    "title": "Name",
                    "type": "string"
                },
                "allow_edits": {
                    "default": False,
                    "title": "Allow Edits",
                    "type": "boolean"
                },
                "preserve_selection": {
                    "default": True,
                    "title": "Preserve Selection",
                    "type": "boolean"
                },
                "preserve_mode": {
                    "default": True,
                    "title": "Preserve Mode",
                    "type": "boolean"
                },
                "padding": {
                    "default": 1.2,
                    "title": "Padding",
                    "type": "number"
                },
                "area_index": {
                    "anyOf": [
                        {
                            "type": "integer"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Area Index"
                }
            },
            "required": [
                "name"
            ],
            "title": "jump_to_view3d_object_data_by_nameArguments",
            "type": "object"
        }
    },
    {
        "name": "render_scene_to_path",
        "description": "\n"
        "Render a still from the scene camera using the current render settings.\n"
        "\n"
        "Use a file name or subpath in Blender's MCP temporary directory,\n"
        "an absolute path, or // relative to a saved blend file. Missing\n"
        "directories are created. Match the scene's still image extension\n"
        "or omit it. Set *overwrite* to True to replace an existing image.\n",
        "inputSchema": {
            "properties": {
                "output_path": {
                    "title": "Output Path",
                    "type": "string"
                },
                "overwrite": {
                    "default": False,
                    "title": "Overwrite",
                    "type": "boolean"
                }
            },
            "required": [
                "output_path"
            ],
            "title": "render_scene_to_pathArguments",
            "type": "object"
        }
    },
    {
        "name": "render_thumbnail_to_path",
        "description": "\n"
        "Render a thumbnail using the scene camera and current render engine.\n"
        "\n"
        "Use a file name or subpath in Blender's MCP temporary directory,\n"
        "an absolute path, or // relative to a saved blend file. Missing\n"
        "directories are created. Match the scene's still image extension\n"
        "or omit it. Set *overwrite* to True to replace an existing image.\n"
        "\n"
        "*long_edge* sets the longer side in pixels (4 to 65536), keeping the scene aspect ratio.\n"
        "*samples* sets the render sample count for Cycles and EEVEE (at least 1).\n"
        "*subdivision_limit* caps render subdivision levels (0 to 32767).\n"
        "Render settings are restored when the job ends.\n",
        "inputSchema": {
            "properties": {
                "output_path": {
                    "title": "Output Path",
                    "type": "string"
                },
                "long_edge": {
                    "default": 320,
                    "title": "Long Edge",
                    "type": "integer"
                },
                "samples": {
                    "default": 16,
                    "title": "Samples",
                    "type": "integer"
                },
                "subdivision_limit": {
                    "default": 1,
                    "title": "Subdivision Limit",
                    "type": "integer"
                },
                "overwrite": {
                    "default": False,
                    "title": "Overwrite",
                    "type": "boolean"
                }
            },
            "required": [
                "output_path"
            ],
            "title": "render_thumbnail_to_pathArguments",
            "type": "object"
        }
    },
    {
        "name": "render_viewport_to_path",
        "description": "\n"
        "Render a still from a 3D viewport using its view and shading.\n"
        "\n"
        "Pass *area_index* from ``get_screenshot_of_window_as_json`` to select\n"
        "one viewport. Otherwise use the active single 3D view or the largest\n"
        "available one. Uses Blender's Viewport Render at scene resolution.\n"
        "Requires a Blender window. For camera renders use ``render_scene_to_path``.\n"
        "\n"
        "Use a file name or subpath in Blender's MCP temporary directory,\n"
        "an absolute path, or // relative to a saved blend file. Missing\n"
        "directories are created. Match the scene's still image extension\n"
        "or omit it. Set *overwrite* to True to replace an existing image.\n",
        "inputSchema": {
            "properties": {
                "output_path": {
                    "title": "Output Path",
                    "type": "string"
                },
                "area_index": {
                    "anyOf": [
                        {
                            "type": "integer"
                        },
                        {
                            "type": "null"
                        }
                    ],
                    "default": None,
                    "title": "Area Index"
                },
                "overwrite": {
                    "default": False,
                    "title": "Overwrite",
                    "type": "boolean"
                }
            },
            "required": [
                "output_path"
            ],
            "title": "render_viewport_to_pathArguments",
            "type": "object"
        }
    },
    {
        "name": "search_api_docs",
        "description": "\n"
        "Full-text search over the bundled Blender Python API reference.\n"
        "\n"
        "Returns a ranked list of hits. Each hit has:\n"
        "\n"
        "- ``path``: file path relative to the bundled docs.\n"
        "- ``text``: the matching paragraph plus ``context``\n"
        "  paragraphs on either side.\n"
        "- ``breadcrumb``: the section path containing the hit\n"
        "  (``Section > Sub-section > ...``).\n"
        "- ``index``: the hit's position in the result list.\n"
        "- ``score``: a relevance score; higher is better.\n"
        "\n"
        "The query is tokenised on whitespace and matched\n"
        "case-insensitively. Every token must appear somewhere in\n"
        "the paragraph body, the file path, or an enclosing section\n"
        "title - in any order. Common English stop-words (``the``,\n"
        "``a``, ``how``, ``to``, ...) are dropped, so natural\n"
        "phrasings like ``\"how to bake\"`` work as expected. Regular\n"
        "expressions are not supported.\n"
        "\n"
        "Use ``context`` to pull more surrounding paragraphs into\n"
        "each hit (symmetric, default 0). Use ``index`` with the\n"
        "position of a previous hit (same query) to get that hit\n"
        "alone with its text widened to its enclosing section.\n"
        "\n"
        "Read-only; consults bundled RST files only.\n",
        "inputSchema": {
            "properties": {
                "query": {
                    "title": "Query",
                    "type": "string"
                },
                "max_results": {
                    "default": 20,
                    "title": "Max Results",
                    "type": "integer"
                },
                "context": {
                    "default": 0,
                    "title": "Context",
                    "type": "integer"
                },
                "index": {
                    "anyOf": [
                        {"type": "integer"},
                        {"type": "null"}
                    ],
                    "default": None,
                    "title": "Index"
                }
            },
            "required": [
                "query"
            ],
            "title": "search_api_docsArguments",
            "type": "object"
        }
    },
    {
        "name": "search_manual_docs",
        "description": "\n"
        "Full-text search over the bundled Blender user manual.\n"
        "\n"
        "Returns a ranked list of hits. Each hit has:\n"
        "\n"
        "- ``path``: file path relative to the bundled docs.\n"
        "- ``text``: the matching paragraph plus ``context``\n"
        "  paragraphs on either side.\n"
        "- ``breadcrumb``: the section path containing the hit\n"
        "  (``Section > Sub-section > ...``).\n"
        "- ``index``: the hit's position in the result list.\n"
        "- ``score``: a relevance score; higher is better.\n"
        "\n"
        "The query is tokenised on whitespace and matched\n"
        "case-insensitively. Every token must appear somewhere in\n"
        "the paragraph body, the file path, or an enclosing section\n"
        "title - in any order. Common English stop-words (``the``,\n"
        "``a``, ``how``, ``to``, ...) are dropped, so natural\n"
        "phrasings like ``\"how to bake\"`` work as expected. Regular\n"
        "expressions are not supported.\n"
        "\n"
        "Use ``context`` to pull more surrounding paragraphs into\n"
        "each hit (symmetric, default 0). Use ``index`` with the\n"
        "position of a previous hit (same query) to get that hit\n"
        "alone with its text widened to its enclosing section.\n"
        "\n"
        "Read-only; consults bundled RST files only.\n",
        "inputSchema": {
            "properties": {
                "query": {
                    "title": "Query",
                    "type": "string"
                },
                "max_results": {
                    "default": 20,
                    "title": "Max Results",
                    "type": "integer"
                },
                "context": {
                    "default": 0,
                    "title": "Context",
                    "type": "integer"
                },
                "index": {
                    "anyOf": [
                        {"type": "integer"},
                        {"type": "null"}
                    ],
                    "default": None,
                    "title": "Index"
                }
            },
            "required": [
                "query"
            ],
            "title": "search_manual_docsArguments",
            "type": "object"
        }
    }
]
# END: EXPECTED_TOOLS


def _list_tools() -> list[dict[str, object]]:
    """
    Starts the MCP server and returns the full tool listing.
    """

    # Async is required because the MCP client SDK is async-only.
    async def _run() -> list[dict[str, object]]:
        env = os.environ.copy()
        env["PYTHONPATH"] = os.path.join(_REPO_DIR, "mcp")
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "blmcp"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return [
                    {
                        "name": t.name,
                        "description": t.description,
                        "inputSchema": t.inputSchema,
                    }
                    for t in result.tools
                ]

    return asyncio.run(_run())


class TestToolListing(unittest.TestCase):
    """
    Checks that the live tool listing matches the frozen snapshot.
    """

    _tools: list[dict[str, object]]

    @classmethod
    def setUpClass(cls) -> None:
        cls._tools = _list_tools()

    def test_tools_match_expected(self) -> None:
        """
        Checks that the live tool listing exactly matches ``EXPECTED_TOOLS``.
        """
        self.assertEqual(self._tools, EXPECTED_TOOLS)


def _update_expected_tools() -> None:
    """
    Re-generates the ``EXPECTED_TOOLS`` block from a live server query.
    """
    import json
    import subprocess

    filepath = os.path.abspath(__file__)
    with open(filepath, "r", encoding="utf-8") as fh:
        source = fh.read()
    begin = source.index("# BEGIN: EXPECTED_TOOLS\n") + len("# BEGIN: EXPECTED_TOOLS\n")
    end = source.index("# END: EXPECTED_TOOLS\n")
    formatted = json.dumps(_list_tools(), indent=4)
    formatted = (
        formatted.replace(": true", ": True")
        .replace(": false", ": False")
        .replace(": null", ": None")
    )
    formatted = formatted.replace("\\n", '\\n"\n"')
    # Also handles the `\n"` case (no trailing empty string).
    formatted = formatted.replace('\\n"\n""', '\\n"')
    formatted = "EXPECTED_TOOLS = " + formatted + "\n"
    with open(filepath, "w", encoding="utf-8") as fh:
        fh.write(source[:begin] + formatted + source[end:])
    subprocess.check_call(["autopep8", "--in-place", filepath])


if __name__ == "__main__":
    if "--update" in sys.argv:
        sys.argv.remove("--update")
        _update_expected_tools()
    else:
        unittest.main()
