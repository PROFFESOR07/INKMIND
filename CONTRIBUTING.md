# Contributing to InkMind

Thank you for helping make InkMind better. Whether you are refining a handwriting baseline, contributing a deterministic diagram generator, improving accessibility, or fixing a documentation typo, contributions are welcome.

---

## Ways to Contribute

- **Good first issues & curated tasks:** Browse [docs/GOOD_FIRST_ISSUES.md](docs/GOOD_FIRST_ISSUES.md) or the GitHub Issues tab for focused, beginner-friendly improvements.
- **Visual & pedagogical themes:** Propose paper backgrounds, pen palettes, or handwriting profiles in `src/inkmind/rendering/themes.py` and `src/inkmind/handwriting/profiles.py`.
- **Deterministic SVG diagrams:** Extend `src/inkmind/diagrams/` with new templates or layout improvements.
- **Document extractors & math fidelity:** Harden parsing for edge-case PDFs, PPTX slide speakers' notes, DOCX tables, or LaTeX expressions.
- **Bug reports & visual feedback:** Use our issue templates in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) and attach screenshots or PDF page crops when reporting layout bugs.

---

## Local Development Setup

### Prerequisites
- **Python 3.11+** (tested across `3.11`, `3.12`, and `3.13`)
- **Playwright Chromium** (required for HTML-to-PDF and raster PNG exports)

### macOS / Linux
```bash
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
playwright install chromium
```

### Windows (PowerShell)
```powershell
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND

py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
playwright install chromium
```

---

## Code Quality Checks

Before opening a pull request, make sure formatting/linting, static typing, and tests pass cleanly without needing any paid API keys:

```bash
ruff check src tests examples
mypy src
pytest -v
```

If your changes touch rendering, themes, CSS, templates, diagrams, or handwriting kinematics:
1. Re-run the demo generator scripts:
   ```bash
   python examples/demos/generate_demos.py
   python examples/demos/generate_cell_showcase.py
   ```
2. Visually inspect the exported `.png` pages and searchable `.pdf` text layer before committing.
3. Attach before/after screenshots to your Pull Request.

---

## Branch & Pull Request Workflow

1. Fork or branch from up-to-date `main`:
   ```bash
   git checkout -b feat/short-descriptive-name
   ```
2. Keep changes focused and modular—avoid unrelated refactors alongside bug fixes.
3. Add or update unit/integration tests under `tests/` for behavioral changes. Do not call live paid LLM/image APIs in tests; mock external network providers cleanly.
4. Never commit `.env` files, personal tokens, cached build outputs (`output/`), or fonts/illustrations lacking explicit compatible open licenses.
5. Open a PR against `main` using the repository PR template.

---

## Licensing & Attribution Check

- **Code:** Contributed source code is licensed under the project's [MIT License](LICENSE).
- **Fonts & Assets:** Do **not** commit proprietary fonts or restricted stock/textbook images. Only bundle open-source fonts (e.g., SIL Open Font License 1.1) or original/permissively licensed artwork, and credit new third-party notices in [`ACKNOWLEDGEMENTS.md`](ACKNOWLEDGEMENTS.md).
