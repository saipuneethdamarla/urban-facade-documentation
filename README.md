# urban-facade-documentation

Give it your stitched street elevations and one data file per street side. It builds an **Adobe InDesign book**
(A4 portrait, 12 mm print margins, numbered sections) with the elevations, a building-by-building analysis and the
summary charts and tables.

![cover and site plan](docs/example_cover_site.png)
![1.3 analysis sheet](docs/example_analysis_spread.png)

*Both images come from the bundled example project. Its values and elevation drawings are invented.*

## Book layout

| Page | Content |
|---|---|
| 0 | empty |
| 1 | cover: title, description, one card per side, key map, façade photos |
| 2 | **1.1 Site plan** (your map, or a placeholder) |
| 3–4 | **1.2 Street elevations**: your stitched elevation sheet (`elevation_spread`, a 2-page PDF or an image), or each side's elevation image stacked |
| 5… | **1.3 Street analysis**: the street runs up the page at 1:250 on A4 (1 m = 4 mm), one spread per 68 m of street. Left page = first side, right page = second side. Elevation, ground-floor tint, tags (S shade/projection, AC, P plants, corner, gate, date), a band of building boxes, and six columns (book no., ground-floor type, street edge, projection/shade, AC, plants) whose cells are as long as the building they describe |
| next 4 | **1.4 Ground floor**, **1.5 Land use and building size**, **1.6 Building height and street edge**, **1.7 Climate streetscape**: strips, stacked bars, grouped column charts, tables |

Total pages = 9 + 2 × (number of 1.3 spreads): a street up to about 68 m gives 11 pages, up to about 128 m gives 13. The numbers on the
charts are computed from your data files, never typed in.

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
2. Crop each stitched elevation to the frontage extent and point `elevation_image` at it. Add `elevation_spread`
   if you already have the two-page 1.2 sheet.
3. Fill one data file per side: buildings in left-to-right order of the elevation image, with width, use,
   ground-floor type, etc. Anything you cannot see is `null`, which the book prints as **not observable**.
4. Run the build and open the `.indd`.

### Two ways to fill the 1.3 sheets

* **Automatic (default).** Each elevation image is cut into rows, rotated and placed next to its ground line, with a band of
  building boxes. The space between the two sides is a labelled placeholder, because the tool has no plan of the street.
* **Your own technical sheet.** If you have a sheet with the plan and the elevations (for example a CAD or vector export), crop it
  into rows (rotated so the street runs up the page) and list them under `sheets.rows`. The tool then only adds the
  analysis (tint, tags and columns) on top and does not draw a band, because your sheet carries its own. See DATA_FORMAT.md.

## What it does not do (yet)

* **It does not read the buildings from the images.** Use, height, ground-floor type and marks are things you enter.
  The tool lays them out and counts them; it does not detect them.
* Widths are placed by proportion across the image. They line up only if the image is cropped to the frontage
  (the tool warns when the image height looks wrong for the tallest building).
* The automatic 1.3 sheets have no street plan or roofs between the two sides; supply a technical sheet for that.
  The tool never draws a plan, a building or a road it was not given.
* Only 1 or 2 sides get the 1.3 sheet layout. With 3–4 sides (or `"layout": "table"`) it falls back to a plain elevation-and-table page per side.
* Maps are placeholders unless you supply images; no north arrow or scale is drawn without a reference.
* Fonts: Arial is used; nothing is packaged. Use File > Package in InDesign before sharing.
* Tested only with InDesign 2027 on Windows. The `.jsx` uses plain ExtendScript, but other versions are untested.

Principles the tool keeps to are in [docs/RULES.md](docs/RULES.md). Run the tests with
`python -m unittest discover -s tests`.

## Licence

MIT, see [LICENSE](LICENSE).
