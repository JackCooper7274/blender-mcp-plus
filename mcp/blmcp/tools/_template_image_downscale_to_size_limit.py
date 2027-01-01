# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

# Inline `_image_downscale_to_size_limit`.

__all__ = ()

# Default PNG budget for a 1 MiB message, allowing for base64 and 2 KiB of JSON.
_IMAGE_SIZE_LIMIT_IN_BYTES = ((1_048_576 - 2048) * 3) // 4


def _image_downscale_to_size_limit(
        tmpdir: str, filepath: str, size_limit_in_bytes: int, *,
        max_width: int, max_height: int, crop: list[int] | None,
) -> bytes:
    """Crop in source pixels, fit within the requested dimensions, then enforce the PNG byte budget."""
    import math
    import os

    if min(max_width, max_height, size_limit_in_bytes) < 0:
        raise ValueError("max_width, max_height and size_limit_in_bytes must be non-negative.")
    if crop is not None and len(crop) != 4:
        raise ValueError("crop must contain four integers [x, y, width, height].")
    limit = size_limit_in_bytes or _IMAGE_SIZE_LIMIT_IN_BYTES
    original_size = os.path.getsize(filepath)
    if crop is None and not (max_width or max_height) and original_size <= limit:
        with open(filepath, "rb") as fh:
            return fh.read()

    import imbuf  # type: ignore[import-not-found]  # pylint: disable=import-error,no-name-in-module
    from bpy import context  # pylint: disable=import-error,no-name-in-module

    filepath_out = os.path.join(tmpdir, "downscaled.png")
    im = imbuf.load(filepath)
    try:
        if crop is not None:
            x, y, w, h = crop
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > im.size[0] or y + h > im.size[1]:
                raise ValueError(
                    "crop [x, y, width, height] must have positive dimensions and fit inside the "
                    "{:d} x {:d} screenshot (origin at bottom left).".format(*im.size)
                )
            # ImBuf uses inclusive bounds.
            im.crop((x, y), (x + w - 1, y + h - 1))

        width, height = im.size
        long_edge = max(width, height)
        scale = 1.0
        if 0 < max_width < width:
            scale = max_width / width
        if 0 < max_height < height:
            scale = min(scale, max_height / height)
        if not (crop or max_width or max_height):
            # Preserve the original HiDPI fallback for an oversized, unconstrained capture.
            scale = 1.0 / max(1.0, context.preferences.system.pixel_size)
        target = max(1, round(long_edge * scale))

        def _encode(edge: int) -> bytes:
            # Always sample the original (possibly cropped) pixels, never a previous resize.
            if edge == long_edge:
                imbuf.write(im, filepath=filepath_out)
            else:
                resized = im.copy()
                try:
                    size = (max(1, round(width * edge / long_edge)), max(1, round(height * edge / long_edge)))
                    resized.resize(size, method='BILINEAR')
                    imbuf.write(resized, filepath=filepath_out)
                finally:
                    resized.free()
            with open(filepath_out, "rb") as fh:
                return fh.read()

        if crop is None and target == long_edge:
            if original_size <= limit:
                with open(filepath, "rb") as fh:
                    return fh.read()
            encoded_size = original_size
        else:
            data = _encode(target)
            if len(data) <= limit:
                return data
            encoded_size = len(data)

        # Estimate the first size from the pixel count, then bisect in pixels.
        # Thin screenshots (e.g. a Timeline) can have a short edge below 64 px.
        low, high = 0, target
        probe = max(1, min(high - 1, int(target * math.sqrt(limit / encoded_size))))
        best = None
        while high - low > 1:
            data = _encode(probe)
            if len(data) <= limit:
                best = data
                if len(data) >= limit - limit // 16:
                    break
                low = probe
            else:
                high = probe
            probe = (low + high) // 2
        if best is None:
            raise ValueError("size_limit_in_bytes is too small for a PNG. Increase it or use 0 for the default.")
        return best
    finally:
        im.free()
