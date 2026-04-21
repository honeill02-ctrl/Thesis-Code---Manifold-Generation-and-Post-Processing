# Manifold Dataset Generation Scripts

This repository contains the two scripts used to generate and prepare manifold images for thesis experiments:

1. `ManifoldGenerator.py` (Fusion 360 script)
2. `ImageResizeRecolour.py` (post-processing script)

## 1) ManifoldGenerator.py

Generates manifold image datasets by:

- Sampling inlet/outlet parameter combinations with Latin Hypercube Sampling (LHS)
- Applying geometric constraints for each inlet/outlet design family
- Writing valid parameter sets into the active Fusion 360 design
- Capturing top-view PNG images using fixed camera settings
- Optionally writing per-image metadata to CSV

### Inputs

- Active Fusion 360 design containing the expected sketch names and user parameters
- Configured parameter ranges in the script
- Active inlet/outlet prefix lists in the script

### Outputs

- PNG images in `OUTPUT_FOLDER`
- Optional CSV file if `CSV_OUTPUT_PATH` is set

## 2) ImageResizeRecolour.py

Batch post-processing script that:

- Crops/combines geometric regions from each source image
- Resizes output to 120x120
- Applies seed-based flood-fill recolouring
- Writes recoloured outputs into a separate folder

### Inputs

- Source image directory defined by `INPUT_DIR`

### Outputs

- Recoloured images in `OUTPUT_DIR`

## Requirements

- Python 3.10+
- Pillow
- NumPy
- Fusion 360 Python API (`adsk`) for running `ManifoldGenerator.py` inside Fusion

Install Python dependencies:

```bash
pip install -r requirements.txt
```

## Notes

- `ManifoldGenerator.py` is intended to run from Fusion 360 Scripts and Add-Ins.
- `ImageResizeRecolour.py` runs as a normal Python script.
- Paths in both scripts are currently configured for the original project directory structure and can be edited at the top of each file.

## Citation

If you reference this code in your thesis, cite this repository and commit hash used for your experiments.
