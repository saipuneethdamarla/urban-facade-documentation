import argparse
import os
import sys

from . import book, indesign
from .data import DataError


def main(argv=None):
    ap = argparse.ArgumentParser(prog="urbandoc", description="Build an InDesign street-documentation book.")
    ap.add_argument("project", help="path to project.json")
    ap.add_argument("--name", default=None, help="output file name (default: project title)")
    ap.add_argument("--run-indesign", action="store_true", help="Windows: open InDesign and build the .indd + preview PDF")
    ap.add_argument("--progid", default="InDesign.Application", help='COM ProgID, e.g. "InDesign.Application.2027"')
    a = ap.parse_args(argv)
    try:
        P, spec, pages, warnings = book.write_spec(a.project)
    except DataError as e:
        print("data error:", e, file=sys.stderr)
        return 2
    name = a.name or P.title
    jsx = indesign.write_jsx(spec, name)
    print("pages: %d\nspec:  %s\nscript: %s" % (pages, spec, jsx))
    for w in warnings:
        print("warning:", w)
    if a.run_indesign:
        indesign.run_windows(jsx, a.progid)
        log = os.path.join(os.path.dirname(spec), name + ".log")
        print(open(log, encoding="utf-8").read() if os.path.exists(log) else "no log written - check InDesign")
    else:
        print("Open the .jsx in InDesign (File > Scripts) or re-run with --run-indesign.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
