# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared, self-contained tool code for framing an object without selecting it."""

__all__ = (
    "Params",
    "focus_object",
)

import math
from typing import Any, NamedTuple


class Params(NamedTuple):
    name: str
    allow_edits: bool = False
    preserve_selection: bool = True
    preserve_mode: bool = True
    padding: float = 1.2
    area_index: int | None = None


def _choose_view(context: Any, obj: Any, params: Params) -> tuple[int, Any]:
    """Prefer the active view, then a usable view in screen order. Never redirect an explicit index."""
    areas = context.window.screen.areas
    if params.area_index is not None:
        if not 0 <= params.area_index < len(areas):
            raise ValueError("Invalid area_index. Refresh the layout with get_screenshot_of_window_as_json.")
        candidates = [(params.area_index, areas[params.area_index])]
    else:
        candidates = sorted(enumerate(areas), key=lambda item: item[1] != context.area)

    reason = "No 3D viewport found."
    for index, area in candidates:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        view = space.region_3d
        if not view or space.region_quadviews:
            reason = "A single 3D view is required. Quad views are left unchanged."
        elif view.view_perspective == "CAMERA":
            reason = "Camera view is protected. Choose another 3D viewport or leave camera view."
        elif space.lock_object or space.lock_cursor:
            reason = "The viewport center is locked to an object or the 3D cursor."
        elif space.local_view and not obj.local_view_get(space):
            reason = "The target is outside local view."
        elif not params.allow_edits and not obj.visible_get(view_layer=context.view_layer, viewport=space):
            reason = "The target is hidden in this viewport."
        else:
            return index, area
    raise ValueError(reason)


def _reveal(obj: Any, layer: Any) -> None:
    """Make one collection path visible when explicitly allowed."""
    def reveal_path(node: Any) -> bool:
        if obj.name not in node.collection.objects and not any(reveal_path(child) for child in node.children):
            return False
        if node.exclude:
            node.exclude = False
        if node.hide_viewport:
            node.hide_viewport = False
        if node.collection.hide_viewport:
            node.collection.hide_viewport = False
        return True

    if not reveal_path(layer.layer_collection):
        raise ValueError("The target is outside the current scene.")
    if obj.hide_viewport:
        obj.hide_viewport = False
    layer.update()
    if obj.name in layer.objects and obj.hide_get(view_layer=layer):
        obj.hide_set(False, view_layer=layer)
        layer.update()


def _framing(obj: Any, space: Any, padding: float) -> tuple[Any, float]:
    """Fit the evaluated bounding box in the current viewport's projection."""
    from mathutils import Vector  # pylint: disable=import-error,no-name-in-module

    view = space.region_3d
    matrix = obj.matrix_world
    bounds = obj.bound_box
    if not bounds or all(tuple(p) == (-1, -1, -1) for p in bounds):
        # Cameras, lights and empties may not have geometry. Pan without changing zoom.
        return matrix.translation, view.view_distance
    corners = [matrix @ Vector(p) for p in bounds]
    center = sum(corners, Vector()) / len(corners)
    rotation = view.view_rotation.inverted()
    offsets = [rotation @ (p - center) for p in corners]
    view.update()
    projection = view.window_matrix
    sx, sy = abs(projection[0][0]), abs(projection[1][1])
    if not (sx and sy):
        raise ValueError("Viewport projection is unavailable.")

    # At each corner, fit both axes in normalized screen coordinates.
    # Perspective has a separate depth for each point. Orthographic
    # projection already includes the inverse of the current view distance.
    extent = [padding * max(abs(p.x) * sx, abs(p.y) * sy) for p in offsets]
    if max(extent) == 0:
        return center, view.view_distance
    if view.view_perspective == "ORTHO":
        distance = max(extent) * view.view_distance
    else:
        distance = max(p.z + max(size, space.clip_start * 1.01) for p, size in zip(offsets, extent))
        if distance - min(p.z for p in offsets) >= space.clip_end:
            raise ValueError("The object would exceed the viewport's far clipping distance.")
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("Cannot calculate a valid view distance.")
    return center, distance


def focus_object(obj: Any, params: Params) -> int:
    """Frame the object and return its viewport's global area index."""
    import bpy  # pylint: disable=import-error,no-name-in-module

    context = bpy.context
    if not math.isfinite(params.padding) or params.padding < 1:
        raise ValueError("padding must be a finite number of at least 1.")
    if not params.preserve_selection and params.preserve_mode and context.mode != "OBJECT":
        raise ValueError("Selecting the target requires Object Mode. Set preserve_mode=False to allow switching.")
    index, area = _choose_view(context, obj, params)
    space = area.spaces.active
    layer = context.view_layer
    if params.allow_edits and not obj.visible_get(view_layer=layer, viewport=space):
        _reveal(obj, layer)
        if not obj.visible_get(view_layer=layer, viewport=space):
            raise ValueError("The target is still hidden in this viewport.")

    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    center, distance = _framing(evaluated, space, params.padding)

    if not params.preserve_mode and context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    if not params.preserve_selection:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        layer.objects.active = obj

    view = space.region_3d
    view.view_location = center
    view.view_distance = distance
    view.update()
    area.tag_redraw()
    return index
