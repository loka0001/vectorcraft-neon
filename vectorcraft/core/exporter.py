import json


def export_layered_svg(
    output_path,
    width,
    height,
    centerlines=None,
    cutlines=None,
    tube_diameter_px=6,
    preview=True,
):
    """
    Writes a layered SVG. Layers: acrylic cut lines (red), tube centerlines (cyan).

    With `preview`, a dark background and a tube-width glow are added for viewing.
    Turn it off for files sent to a cutter, so only real paths are in them.

    The drawing is enlarged to fit cut lines that extend past the source image.
    """
    centerlines = centerlines or []
    cutlines = [c for c in (cutlines or []) if len(c) >= 3]

    # Leave room around cut lines so their stroke is not clipped at the edge.
    margin = 4
    points = [p for path in cutlines for p in path]
    left = min([0] + [p[0] - margin for p in points])
    top = min([0] + [p[1] - margin for p in points])
    view_width = max([width] + [p[0] + margin for p in points]) - left
    view_height = max([height] + [p[1] + margin for p in points]) - top

    svg_parts = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {view_width} {view_height}" width="{view_width}px" height="{view_height}px" version="1.1">',
    ]
    if preview:
        svg_parts.extend([
            '  <defs>',
            '    <filter id="neon-glow" x="-20%" y="-20%" width="140%" height="140%">',
            '      <feGaussianBlur stdDeviation="3" result="blur" />',
            '      <feMerge>',
            '        <feMergeNode in="blur" />',
            '        <feMergeNode in="SourceGraphic" />',
            '      </feMerge>',
            '    </filter>',
            '  </defs>',
            f'  <rect x="{left}" y="{top}" width="{view_width}" height="{view_height}" fill="#121216" />',
        ])

    # Layer 1: Acrylic Cutline (Backplate)
    if cutlines:
        svg_parts.append('  <g id="layer_acrylic_cutline" stroke="#FF2A2A" stroke-width="2" fill="none">')
        for idx, path in enumerate(cutlines):
            svg_parts.append(f'    <path d="{_points_to_svg_path(path, closed=True)}" id="cutline_{idx}" />')
        svg_parts.append('  </g>')

    # Layer 2: Neon Tube Glow Simulation (Physical Tube Width)
    if preview and centerlines:
        svg_parts.append(f'  <g id="layer_neon_tube_preview" stroke="#00F0FF" stroke-width="{tube_diameter_px}" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0.45" filter="url(#neon-glow)">')
        for idx, path in enumerate(centerlines):
            d_path = _points_to_svg_path(path, closed=False)
            svg_parts.append(f'    <path d="{d_path}" id="tube_glow_{idx}" />')
        svg_parts.append('  </g>')

    # Layer 3: Neon Centerlines (Toolpath for Production)
    if centerlines:
        svg_parts.append('  <g id="layer_neon_centerline" stroke="#00FFFF" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round">')
        for idx, path in enumerate(centerlines):
            d_path = _points_to_svg_path(path, closed=False)
            svg_parts.append(f'    <path d="{d_path}" id="centerline_{idx}" />')
        svg_parts.append('  </g>')

    svg_parts.append('</svg>')

    content = "\n".join(svg_parts)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return output_path


def export_json_paths(output_path, centerlines, cutlines, width, height):
    """Exports raw vector path coordinate arrays for API integrations."""
    data = {
        "dimensions": {"width": width, "height": height},
        "centerlines": [
            [{"x": round(float(pt[0]), 2), "y": round(float(pt[1]), 2)} for pt in path]
            for path in centerlines
        ],
        "cutlines": [
            [{"x": round(float(pt[0]), 2), "y": round(float(pt[1]), 2)} for pt in path]
            for path in cutlines
        ],
        "stats": {
            "total_paths": len(centerlines),
            "total_tube_length_px": round(sum(_compute_path_length(p) for p in centerlines), 2)
        }
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return output_path


def _points_to_svg_path(points, closed=False):
    """Converts a sequence of (x, y) tuples into an SVG path 'd' string."""
    if not points:
        return ""
    d_parts = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    for pt in points[1:]:
        d_parts.append(f"L {pt[0]:.2f} {pt[1]:.2f}")
    if closed:
        d_parts.append("Z")
    return " ".join(d_parts)


def _compute_path_length(path):
    """Calculates cumulative euclidean length of polyline."""
    length = 0.0
    for i in range(len(path) - 1):
        dx = path[i+1][0] - path[i][0]
        dy = path[i+1][1] - path[i][1]
        length += (dx**2 + dy**2)**0.5
    return length
