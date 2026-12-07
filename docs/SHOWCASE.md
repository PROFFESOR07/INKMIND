# InkMind Showcase Gallery

Real notebook pages rendered directly by InkMind's composition, handwriting kinematics, KaTeX, SVG diagram, and Playwright Chromium export pipeline (`A4 Portrait`, `200 DPI` PNG + searchable PDF + standalone HTML + SVG + Markdown).

> [!NOTE]
> **Image generation disclosure:** InkMind defaults to `INKMIND_IMAGE_PROVIDER=none` so anyone can run demos and tests with zero paid API keys. Where raster editorial illustrations appear below (*Battles of Panipat* illustrated edition and *Cell Structure*), InkMind overlaid handwritten InkMind labels and notebook typography onto **pregenerated archival-style sketches** via `pregenerated_asset_path`. Where no raster image was supplied (*Gradient Descent v2 Comparison*), InkMind intentionally renders an honest **Pending AI Illustration** frame rather than faking imagery.

---

## 1. History — The Three Battles of Panipat (`illustrated_science_notebook`)

Exam-ready synthesis comparing Babur (1526), Hemu & Akbar/Bairam Khan (1556), and Ahmad Shah Abdali vs. the Maratha Empire (1761), generated with `/inkmind-illustrated` (`content_density="descriptive"`, `page_flow="continuous"`).

| Opening Overview & Strategic Map | Second Battle (1556) & First Battle Schematic | Third Battle (1761) Tactical Camp & Artillery |
| :---: | :---: | :---: |
| ![Battles of Panipat Cover Spread](assets/hero_notebook.png) | ![Second Battle of Panipat Spread](assets/illustrated_science_notebook.png) | ![Third Battle of Panipat Spread](assets/full_page_preview.png) |

**How it was built:** Archival ink sketches combined with InkMind's handwriting-profile rendering, yellow highlighter definitions, orange margin reminders, and handwritten diagram label chips (`Caveat` / `Kalam` / `PatrickHand`).

---

## 2. Biology — Cell Structure (`illustrated_science_notebook` + `compact` + `continuous`)

Generated directly via [`examples/demos/generate_cell_showcase.py`](../examples/demos/generate_cell_showcase.py) (`100/100` validation score across all 5 export formats).

| Page 1: Eukaryotic Organelle Plate | Page 2: Aerobic Respiration & Secretory Flowchart |
| :---: | :---: |
| ![Eukaryotic Cell Structure Page 1](assets/biology_cell_structure.png) | ![Endomembrane Pathway & Table Page 2](assets/biology_cell_flowchart.png) |

**Key elements visible:**
- Cream archival fountain-pen eukaryotic cell cross-section ([`examples/assets/eukaryotic_animal_cell_sketch.jpg`](../examples/assets/eukaryotic_animal_cell_sketch.jpg)) paired with editable InkMind organelle label pills (`Plasma Membrane`, `Nucleus & Nucleolus`, `Rough ER`, `Mitochondria`, `Golgi Apparatus`, `Vesicles`).
- KaTeX-rendered aerobic respiration equation, "Watch out" misconception box, Prokaryotic vs. Eukaryotic comparison table, and deterministic rough-to-trans secretory pathway `flowchart` SVG.

---

## 3. Electrical Engineering — Transformer Working Principle (`engineering_journal`)

Generated via [`examples/demos/generate_demos.py`](../examples/demos/generate_demos.py) (zero external API keys; 100% deterministic annotated SVG schematic + KaTeX equations).

![Transformer Working Principle](assets/engineering_journal.png)

**Highlights:** Blueprint-inspired graph paper grid, annotated `electrical_transformer` SVG diagram (primary coil $N_p$, laminated iron core flux $\Phi(t)$, secondary coil $N_s$), coupled-gears analogy, and Faraday's induced EMF equation.

---

## 4. Finance — Startup Valuation & Equity Dilution (`colourful_whiteboard`)

Generated via [`examples/demos/generate_demos.py`](../examples/demos/generate_demos.py) using bright whiteboard visual hierarchy, worked numerical steps, and pre-money/post-money cap-table breakdowns.

![Startup Valuation Whiteboard](assets/colourful_whiteboard.png)

---

## 5. Machine Learning — Gradient Descent: Compact vs. Descriptive (`INKMIND_IMAGE_PROVIDER=none`)

Generated side-by-side via [`examples/demos/generate_v2_comparison.py`](../examples/demos/generate_v2_comparison.py) using the exact same Machine Learning concepts to contrast density modes, typography, and transparent pending-asset placeholders when `INKMIND_IMAGE_PROVIDER=none`.

| Compact + `academic_sketchbook` | Descriptive + `illustrated_science_notebook` | Continuous Flow (`page_flow="continuous"`) |
| :---: | :---: | :---: |
| ![Compact Academic Sketchbook](assets/compact_vs_descriptive_compact.png) | ![Descriptive Science Notebook](assets/compact_vs_descriptive_descriptive.png) | ![Continuous Flow Academic Sketchbook](assets/academic_sketchbook.png) |

---

## Reproduce the Repo Demos Locally

```bash
python examples/demos/generate_demos.py
python examples/demos/generate_v2_comparison.py
python examples/demos/generate_cell_showcase.py
```

Outputs are written under `examples/generated/` in `.pdf`, `.png`, `.svg`, `.html`, and `.md` formats.
