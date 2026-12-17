# Rules the tool follows

These come from the documentation brief the tool was built for and are enforced in the code:

1. **Nothing is invented.** A value that is not in the data file is printed as *not observable* and is excluded from counts and averages.
2. **Not seen is not absent.** Marks (air-conditioning, plants, shade) describe what is visible in the supplied images only.
3. **No performance claims from photographs.** No thermal, sun or shade performance is stated.
4. **Estimates are labelled.** The page notes state that widths, heights and edge distances are estimates unless you say they were surveyed (the per-building `estimated` field is read but does not yet change the labels).
5. **No fabricated maps.** Key map and site plan are placeholders until you supply an image. No north arrow or scale is drawn without a reference.
6. **Existing files are never overwritten.** The InDesign script refuses to write over an existing `.indd`; rename or move the old one first.
7. **The tool only stops an InDesign it started.** `--run-indesign` quits InDesign afterwards only if it was not already running.
