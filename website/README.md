# website

Static site (Vite and TypeScript, no framework) for the study.

- Install and build: `npm ci && npm run build`. The build first runs build/project_data.py, which reads results/, claims.json and the MNIST test label file (`RRR_MNIST_DIR`, or `../../cache/datasets/mnist/` relative to the package) and writes public/data.json; output goes to dist/.
- Check: `npm run check` runs build/check_projection.py (claims, labels, per-seed values and the 12 saved cases against the npz files).
- Preview: `npm run preview` serves dist/ on 127.0.0.1.
- Base path: set `SITE_BASE` before the build (default `./`).
- build/decoy_cases.py regenerates build/cases.json with the package environment; build/npz_read.py reads npz files without numpy.
- tools/check_export.py checks an exported case file: `python3 tools/check_export.py <export.json>`.
- UI-SPEC.md, palette.json, design-entry.json and UNSLOP_REVIEW.md record the design; qa.config.json drives the QA run whose reports are in ../qa/.
