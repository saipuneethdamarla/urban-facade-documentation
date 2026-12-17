// Draws a book spec (written by urbandoc) into a new InDesign document.
// The values between the double underscores are filled in by urbandoc/indesign.py.
var SPEC = __SPEC__;
var OUT_INDD = "__OUT_INDD__";
var OUT_PDF = "__OUT_PDF__";
var LOG_FILE = "__LOG__";
var log = [];
try {
  (function () {
    var f = new File(OUT_INDD);
    if (f.exists) { throw "refusing to overwrite " + OUT_INDD; }
    var oldUI = app.scriptPreferences.userInteractionLevel;
    app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
    var doc = app.documents.add();
    with (doc.documentPreferences) { facingPages = true; pageWidth = "210mm"; pageHeight = "297mm"; pagesPerDocument = SPEC.pages; }
    doc.viewPreferences.horizontalMeasurementUnits = MeasurementUnits.MILLIMETERS;
    doc.viewPreferences.verticalMeasurementUnits = MeasurementUnits.MILLIMETERS;
    try { doc.viewPreferences.rulerOrigin = RulerOrigin.SPREAD_ORIGIN; } catch (e) {}
    for (var pi = 0; pi < doc.pages.length; pi++) {
      with (doc.pages[pi].marginPreferences) { top = "12mm"; bottom = "12mm"; left = "12mm"; right = "12mm"; }
    }
    var cols = {};
    function col(h) {
      if (cols[h]) return cols[h];
      var r = parseInt(h.substr(1, 2), 16), g = parseInt(h.substr(3, 2), 16), b = parseInt(h.substr(5, 2), 16);
      var c = doc.colors.add({ name: "C" + h.substr(1), model: ColorModel.PROCESS, space: ColorSpace.RGB, colorValue: [r, g, b] });
      cols[h] = c; return c;
    }
    var NONE = doc.swatches.itemByName("None");
    log.push("spreads=" + doc.spreads.length + " pages=" + doc.pages.length);
    for (var si = 0; si < SPEC.spreads.length; si++) {
      var sp = doc.spreads[si], P = SPEC.spreads[si];
      for (var i = 0; i < P.length; i++) {
        var p = P[i], k = p[0];
        try {
          if (k === "r") {
            var r = sp.rectangles.add({ geometricBounds: [p[2], p[1], p[4], p[3]] });
            r.fillColor = col(p[5]);
            if (p[6]) { r.strokeColor = col(p[6]); r.strokeWeight = p[7]; } else { r.strokeColor = NONE; }
            if (p[8] < 100) r.fillTransparencySettings.blendingSettings.opacity = p[8];
          } else if (k === "l") {
            var l = sp.graphicLines.add(); l.paths[0].entirePath = [[p[1], p[2]], [p[3], p[4]]];
            l.strokeColor = col(p[5]); l.strokeWeight = p[6];
          } else if (k === "o") {
            var o = sp.ovals.add({ geometricBounds: [p[2] - p[3], p[1] - p[3], p[2] + p[3], p[1] + p[3]] });
            o.fillColor = col(p[4]); o.strokeColor = NONE;
          } else if (k === "i") {
            var im = sp.rectangles.add({ geometricBounds: [p[2], p[1], p[4], p[3]] });
            im.strokeColor = NONE; im.fillColor = NONE;
            var pf = new File(p[5]);
            if (!pf.exists) { log.push("missing image " + p[5]); continue; }
            im.place(pf); im.fit(FitOptions.CONTENT_TO_FRAME);
          } else if (k === "p") {
            var pfile = new File(p[5]);
            if (!pfile.exists) { log.push("missing pdf " + p[5]); continue; }
            app.pdfPlacePreferences.pageNumber = p[6];
            try { app.pdfPlacePreferences.pdfCrop = PDFCrop.CROP_MEDIA; } catch (e) {}
            var pr = sp.rectangles.add({ geometricBounds: [p[2], p[1], p[4], p[3]] });
            pr.strokeColor = NONE; pr.fillColor = NONE;
            pr.place(pfile); pr.fit(FitOptions.CONTENT_TO_FRAME);
          } else if (k === "t") {
            var cx = p[1], cy = p[2], w = p[3], h = p[4];
            var t = sp.textFrames.add({ geometricBounds: [cy - h / 2, cx - w / 2, cy + h / 2, cx + w / 2] });
            t.contents = p[5];
            with (t.textFramePreferences) {
              insetSpacing = [0, 0, 0, 0];
              verticalJustification = (p[10] === "m") ? VerticalJustification.CENTER_ALIGN : VerticalJustification.TOP_ALIGN;
            }
            var st = t.parentStory; st.pointSize = p[6]; st.leading = p[6] * 1.28; st.fillColor = col(p[7]);
            try { st.appliedFont = app.fonts.itemByName("Arial"); st.fontStyle = p[8] ? "Bold" : "Regular"; } catch (e) {}
            st.justification = (p[9] === "l") ? Justification.LEFT_ALIGN : ((p[9] === "r") ? Justification.RIGHT_ALIGN : Justification.CENTER_ALIGN);
            if (p[11] === 90 || p[11] === 270) {
              t.transform(CoordinateSpaces.PASTEBOARD_COORDINATES, AnchorPoint.CENTER_ANCHOR,
                app.transformationMatrices.add({ counterclockwiseRotationAngle: p[11] }));
            }
          }
        } catch (e2) { log.push("item " + si + ":" + i + " " + k + " " + e2); }
      }
    }
    doc.save(f);
    try {
      app.pdfExportPreferences.pageRange = PageRange.ALL_PAGES;
      doc.exportFile(ExportFormat.PDF_TYPE, new File(OUT_PDF), false, app.pdfExportPresets.itemByName("[High Quality Print]"));
    } catch (e) { log.push("pdf export failed: " + e); }
    var over = 0;
    for (var q = 0; q < doc.stories.length; q++) {
      if (doc.stories[q].overflows) { over++; log.push("OVERSET: " + doc.stories[q].contents.substr(0, 60)); }
    }
    log.push("overset=" + over + " items=" + doc.allPageItems.length);
    doc.close(SaveOptions.NO);
    app.scriptPreferences.userInteractionLevel = oldUI;
  })();
} catch (err) { log.push("ERROR " + err + (err.line ? " line " + err.line : "")); }
var lf = new File(LOG_FILE); lf.encoding = "UTF-8"; lf.open("w"); lf.write(log.join("\n")); lf.close();
