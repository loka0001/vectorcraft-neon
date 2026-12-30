"""Shape-level regression tests."""
import json

import numpy as np
from PIL import Image, ImageDraw

from vectorcraft.cli import main
from vectorcraft.core.binarizer import binarize_image
from vectorcraft.core.cutline import compute_cutlines, connected_components
from vectorcraft.core.exporter import export_layered_svg
from vectorcraft.core.skeleton import zhang_suen_thinning
from vectorcraft.core.tracer import trace_skeleton_paths


def test_separate_letters_each_get_a_cut_line():
    mask = np.zeros((100, 300), dtype=bool)
    mask[40:60, 20:40] = True
    mask[40:60, 250:270] = True
    cutlines = compute_cutlines(mask, offset_pixels=10)
    assert len(cutlines) == 2
    assert max(x for x, _ in cutlines[1]) > 270


def test_components_join_diagonally():
    mask = np.eye(5, dtype=bool)
    assert len(list(connected_components(mask))) == 1


def test_ring_is_traced_as_a_closed_loop():
    img = Image.new("L", (120, 120), 255)
    ImageDraw.Draw(img).ellipse([20, 20, 100, 100], outline=0, width=8)
    paths = trace_skeleton_paths(zhang_suen_thinning(binarize_image(img)), epsilon=1.0)
    assert len(paths) == 1
    assert paths[0][0] == paths[0][-1]


def test_junction_strokes_meet():
    mask = np.zeros((41, 41), dtype=bool)
    mask[20, 5:36] = True
    mask[5:36, 20] = True
    paths = trace_skeleton_paths(mask)
    assert len(paths) == 4
    assert all((20, 20) in (path[0], path[-1]) for path in paths)


def test_transparent_background_is_not_read_as_ink():
    img = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([20, 20, 40, 40], fill=(0, 0, 0, 255))
    binary = binarize_image(img)
    assert binary[30, 30] and not binary[5, 5]
    img = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([20, 20, 40, 40], fill=(255, 255, 255, 255))
    binary = binarize_image(img)
    assert binary[30, 30] and not binary[5, 5]


def test_production_svg_has_only_cut_and_tube_paths(tmp_path):
    out = tmp_path / "p.svg"
    cut = [[(-5, -5), (50, -5), (50, 50), (-5, -5)]]
    export_layered_svg(str(out), 40, 40, [[(0, 0), (10, 10)]], cutlines=cut, preview=False)
    svg = out.read_text()
    assert "<rect" not in svg and "filter" not in svg
    assert 'viewBox="-9 -9 63 63"' in svg  # nothing is clipped


def test_cli_writes_svg_and_json(tmp_path, monkeypatch):
    img = Image.new("L", (80, 80), 255)
    ImageDraw.Draw(img).line([(10, 40), (70, 40)], fill=0, width=8)
    img.save(tmp_path / "logo.png")
    argv = ["vectorcraft", str(tmp_path / "logo.png"), "-o", str(tmp_path / "out.svg"),
            "--json", str(tmp_path / "out.json"), "--production"]
    monkeypatch.setattr("sys.argv", argv)
    main()
    assert "centerline_0" in (tmp_path / "out.svg").read_text()
    assert json.loads((tmp_path / "out.json").read_text())["cutlines"]


def test_nothing_is_cut_inside_a_plate():
    mask = np.zeros((300, 300), dtype=bool)
    mask[50:250, 50:250] = True
    mask[58:242, 58:242] = False
    mask[145:155, 145:155] = True
    assert len(compute_cutlines(mask, offset_pixels=20)) == 1
