import numpy as np
from PIL import Image, ImageFilter

from .tracer import simplify_path


def compute_cutlines(binary_mask, offset_pixels=25, epsilon=2.0):
    """
    Outer backing-plate cut lines, offset around the artwork.

    Parts of the artwork closer together than twice the offset share one plate.
    Parts further apart each get their own, so nothing is left without a cut line.

    Returns a list of closed polylines [(x, y), ...], one per plate.
    """
    if not np.any(binary_mask):
        return []

    # Pad so the offset can grow past the image edge
    pad = int(offset_pixels * 1.5) + 10
    padded = np.pad(binary_mask.astype(np.uint8) * 255, pad, mode="constant", constant_values=0)

    # Dilate, then blur and threshold to round sharp corners
    filter_size = max(3, int(offset_pixels * 2) | 1)
    dilated = Image.fromarray(padded).filter(ImageFilter.MaxFilter(size=filter_size))
    smoothed = dilated.filter(ImageFilter.GaussianBlur(radius=max(1.0, offset_pixels * 0.15)))
    plates = np.array(smoothed) > 120

    # Holes are not cut: keep only what the outside background cannot reach, which
    # also swallows anything sitting inside a hole. The padding makes (0, 0) outside.
    outside = next(region for region in connected_components(~plates) if region[0, 0])
    plates = ~outside

    cutlines = []
    for component in connected_components(plates):
        contour = trace_outer_boundary(component)
        simplified = simplify_path([(x - pad, y - pad) for (x, y) in contour], epsilon=epsilon)
        if len(simplified) < 3:
            continue
        if simplified[0] != simplified[-1]:
            simplified.append(simplified[0])
        cutlines.append(simplified)
    return cutlines


def connected_components(mask):
    """Yields one boolean mask per 8-connected region, using row runs and union-find."""
    parent = []
    runs = []  # (row, start, end_exclusive, label)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    previous = []
    for y, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0]))))
        current = []
        for start, end in zip(edges[::2], edges[1::2], strict=True):
            label = len(parent)
            parent.append(label)
            for p_start, p_end, p_label in previous:
                if start <= p_end and p_start <= end:  # touching, diagonals included
                    parent[find(p_label)] = find(label)
            current.append((start, end, label))
            runs.append((y, start, end, label))
        previous = current

    groups = {}
    for y, start, end, label in runs:
        groups.setdefault(find(label), []).append((y, start, end))
    for members in groups.values():
        component = np.zeros(mask.shape, dtype=bool)
        for y, start, end in members:
            component[y, start:end] = True
        yield component


def trace_outer_boundary(binary_mask):
    """Traces the outer boundary of a single connected shape (Moore neighbourhood)."""
    ys, xs = np.where(binary_mask)
    if len(ys) == 0:
        return []

    start = (int(xs[0]), int(ys[0]))  # top-most, then left-most
    # Clockwise, starting North
    dirs = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    height, width = binary_mask.shape

    def step(point, back_dir):
        for i in range(1, 9):
            d = (back_dir + i) % 8
            x, y = point[0] + dirs[d][0], point[1] + dirs[d][1]
            if 0 <= x < width and 0 <= y < height and binary_mask[y, x]:
                return (x, y), (d + 4) % 8
        return None, back_dir

    boundary = [start]
    current, back_dir = step(start, 6)  # entered from the West
    second = current
    while current is not None and len(boundary) <= binary_mask.size:
        boundary.append(current)
        following, back_dir = step(current, back_dir)
        # Done when the walk is about to repeat its first move.
        if current == start and following == second:
            break
        current = following
    return boundary
