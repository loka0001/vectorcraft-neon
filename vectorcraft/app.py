"""
VectorCraft-Neon Studio: Streamlit app for tuning and downloading the vector layers.

Run with: streamlit run vectorcraft/app.py
"""

import os
import tempfile

import numpy as np
import streamlit as st
from PIL import Image, UnidentifiedImageError

from vectorcraft.core.binarizer import binarize_image
from vectorcraft.core.cutline import compute_cutlines
from vectorcraft.core.exporter import export_layered_svg
from vectorcraft.core.skeleton import zhang_suen_thinning
from vectorcraft.core.tracer import trace_skeleton_paths

# Tracing is pure Python, so very large uploads are scaled down to stay responsive.
MAX_SIDE = 1600
SAMPLE = os.path.join(os.path.dirname(__file__), "..", "demo", "sample_logo.png")

st.set_page_config(page_title="VectorCraft-Neon Studio", page_icon="⚡", layout="wide")

st.title("VectorCraft-Neon Studio")
st.write("Turn a raster logo into neon tube centerlines and acrylic backing cut lines.")

# The upload controls stay in the page so they are visible on a phone.
uploaded_file = st.file_uploader("Logo (PNG or JPG)", type=["png", "jpg", "jpeg"])
use_sample = st.checkbox("Use the sample logo", value=False, disabled=uploaded_file is not None)

with st.sidebar:
    st.header("Settings")
    offset_px = st.slider("Cut-line offset (px)", min_value=10, max_value=60, value=25, step=5)
    tube_width = st.slider("Tube diameter (px)", min_value=2, max_value=16, value=6, step=2)
    epsilon = st.slider("Path simplification", min_value=0.5, max_value=5.0, value=1.5, step=0.5)
    invert = st.checkbox("Invert foreground and background", value=False)


def render_svg(width, height, centerlines, cutlines, tube, preview):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "layers.svg")
        export_layered_svg(path, width, height, centerlines, cutlines=cutlines,
                           tube_diameter_px=tube, preview=preview)
        with open(path, encoding="utf-8") as handle:
            return handle.read()


source = uploaded_file or (SAMPLE if use_sample else None)
if source is None:
    st.info("Upload a logo, or tick **Use the sample logo**.")
    st.stop()

try:
    image = Image.open(source)
    image.load()
except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
    st.error("That file could not be read as an image. Try a PNG or JPG.")
    st.stop()

if max(image.size) > MAX_SIDE:
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    st.caption(f"Scaled to {image.width} x {image.height} px for processing.")

with st.spinner("Tracing..."):
    binary = binarize_image(image, invert=invert)
    centerlines = trace_skeleton_paths(zhang_suen_thinning(binary), min_length=4, epsilon=epsilon)
    cutlines = compute_cutlines(binary, offset_pixels=offset_px, epsilon=epsilon)

if not centerlines:
    st.warning("No artwork was found. Try inverting foreground and background.")
    st.stop()

total_length = sum(float(np.linalg.norm(np.diff(np.array(p, dtype=float), axis=0), axis=1).sum()) for p in centerlines)
left, middle, right = st.columns(3)
left.metric("Tube paths", len(centerlines))
middle.metric("Tube length", f"{total_length:.0f} px")
right.metric("Backing plates", len(cutlines))

original, vectors = st.columns(2)
original.subheader("Input")
original.image(image, width="stretch")
vectors.subheader("Vector layers")
vectors.image(render_svg(image.width, image.height, centerlines, cutlines, tube_width, True), width="stretch")
vectors.download_button(
    "Download cutter SVG",
    data=render_svg(image.width, image.height, centerlines, cutlines, tube_width, False),
    file_name="neon_layers.svg",
    mime="image/svg+xml",
    help="Cut lines and tube centerlines only, without the preview background.",
)
