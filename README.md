# urban-facade-documentation

Give it your stitched street elevations and one data file per street side. It builds an **Adobe InDesign book**
(A4 portrait, 12 mm print margins, numbered sections) with the elevations, a building-by-building analysis and the
summary charts and tables.

![analysis spread](docs/example_analysis_spread.png)
![charts](docs/example_pages_1_4_1_5.png)

*Both images come from the bundled example project, whose values are invented.*

## Book layout

| Page | Content |
|---|---|
| 0 | empty |
| 1 | cover: title, auto-written description, side cards, key map, façade photos |
| 2 | **1.1 Site plan** (your map, or a placeholder) |
| 3–4 | **1.2 Street elevations**: each side's stitched elevation, full width |
| 5… | **1.3 Street analysis**: one spread per side. Elevation, a band per building, and a table (name, use, width, height, ground floor, street edge, shade/projection, air-conditioning, plants) whose columns follow the building widths |
| next 4 | **1.4 Ground floor**, **1.5 Land use and building size**, **1.6 Building height and street edge**, **1.7 Climate streetscape**: strips, stacked bars, grouped column charts, tables |

Two sides give 13 pages. The numbers on the charts are computed from your data files, never typed in.

## Quick start

```powershell
pip install -r requirements.txt          # optional: Pillow, PyMuPDF
python -m urbandoc examples/example_project/project.json                  # writes out/book_spec.json and out/<title>.jsx
python -m urbandoc examples/example_project/project.json --run-indesign   # Windows: also builds the .indd and a preview PDF
```

* **Windows:** `--run-indesign` drives InDesign through COM. If your install uses a versioned ProgID, add
  `--progid InDesign.Application.2027` (use your version).
* **macOS / manual:** run the generated `.jsx` from InDesign (File > Scripts > Other Script).
* The script refuses to overwrite an existing `.indd`.

## Your own street

1. Copy `examples/example_project/` and edit `project.json` (see [docs/DATA_FORMAT.md](docs/DATA_FORMAT.md)).
2. Crop each stitched elevation to the frontage extent and point `elevation_image` at it.
3. Fill one data file per side: buildings in left-to-right order, with width, use, ground-floor type, etc.
   Anything you cannot see is `null`, which the book prints as **not observable**.
4. Run the build and open the `.indd`.

## What it does not do (yet)

* **It does not read the buildings from the images.** Use, height, ground-floor type and marks are things you enter.
  The tool lays them out and counts them; it does not detect them.
* Widths are placed by proportion across the image. They line up only if the image is cropped to the frontage.
* The 1.3 pages are a generic elevation + table layout. The "analysis bands drawn over the technical sheet" layout is not part of this repo.
* Maps are placeholders unless you supply images; no north arrow or scale is drawn without a reference.
* Fonts: Arial is used; nothing is packaged. Use File > Package in InDesign before sharing.
* Tested only with InDesign 2027 on Windows. The `.jsx` uses plain ExtendScript, but other versions are untested.

Principles the tool keeps to are in [docs/RULES.md](docs/RULES.md). Run the tests with
`python -m unittest discover -s tests`.

## Licence

MIT, see [LICENSE](LICENSE).
