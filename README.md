# VectorCraft-Neon

[![ci](https://github.com/loka0001/vectorcraft-neon/actions/workflows/ci.yml/badge.svg)](https://github.com/loka0001/vectorcraft-neon/actions/workflows/ci.yml)

Turns a raster logo into the two things a neon sign workshop needs: single-line tube centerlines and an offset cut line for the acrylic backing, as a layered SVG.

![The studio: a sample logo next to its traced neon centerlines and backing cut line](docs/screenshot.png)

## Why

A neon tube follows one line down the middle of a stroke, not its outline. Drawing those lines and the backing shape by hand is slow. This gives a starting drawing that a designer can clean up.

## How to run

Python 3.10 or later.

```bash
git clone https://github.com/loka0001/vectorcraft-neon.git
cd vectorcraft-neon
pip install -e .[studio]

# Web studio at http://127.0.0.1:8501
streamlit run vectorcraft/app.py

# Command line
vectorcraft demo/sample_logo.png -o neon.svg --json toolpath.json --production
```

| Option | Default | Meaning |
|---|---|---|
| `-o` | `output_neon.svg` | Output SVG |
| `--offset` | 25 | Backing margin around the artwork, in pixels |
| `--tube-width` | 6 | Tube diameter in the preview, in pixels |
| `--epsilon` | 1.5 | Path simplification tolerance |
| `--min-length` | 5 | Shorter stray branches are dropped as noise |
| `--invert` | off | Swap foreground and background |
| `--production` | off | Only cut and tube paths, no preview background or glow |
| `--json` | none | Also write the coordinates |

All sizes are pixels. Scale the SVG to millimetres in your CAD or laser software.

## How it works

```mermaid
flowchart LR
  A[PNG / JPG] --> B[Flatten transparency<br/>+ Otsu threshold]
  B --> C[Zhang-Suen thinning] --> D[Trace skeleton graph]
  B --> E[Dilate by the offset] --> F[Trace each plate]
  D --> G[Douglas-Peucker] --> H[Layered SVG / JSON]
  F --> G
```

- Strokes meet at junctions, and closed shapes such as an `O` come out as closed loops.
- Parts of a logo closer than twice the offset share a plate. Separate parts each get their own.
- Only NumPy and Pillow do the image work. Streamlit is needed only for the studio.

## Limits

- Thinning suits strokes and script. Solid shapes, like the bolt in the sample, give a branching skeleton that needs manual editing.
- Holes inside a backing plate are not cut.
- Tracing runs in Python, so the studio scales uploads down to 1600 px.

## Test

```bash
pip install -e .[studio,dev]
pytest
```

CI runs lint, tests and the sample script on Python 3.10, 3.11 and 3.12.

## License

[MIT](LICENSE). Algorithm references are in [ATTRIBUTION.md](ATTRIBUTION.md), libraries in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
