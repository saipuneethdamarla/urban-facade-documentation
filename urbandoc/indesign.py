"""Write the InDesign script for a spec and (on Windows) run it through InDesign's COM interface."""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.path.dirname(HERE), "indesign", "book_template.jsx")


def write_jsx(spec_path, name):
    out = os.path.dirname(spec_path)
    with open(spec_path, encoding="utf-8") as f:
        spec = f.read()
    with open(TEMPLATE, encoding="utf-8") as f:
        t = f.read()
    q = lambda p: p.replace("\\", "/")
    t = (t.replace("__SPEC__", spec).replace("__OUT_INDD__", q(os.path.join(out, name + ".indd")))
          .replace("__OUT_PDF__", q(os.path.join(out, name + " (preview).pdf")))
          .replace("__LOG__", q(os.path.join(out, name + ".log"))))
    jsx = os.path.join(out, name + ".jsx")
    with open(jsx, "w", encoding="utf-8") as f:
        f.write(t)
    return jsx


def run_windows(jsx, progid="InDesign.Application"):
    """Run the script in InDesign (Windows only). Quits InDesign afterwards ONLY if this call started it."""
    ps = r'''
$ErrorActionPreference = "Stop"
$was = @(Get-Process -Name InDesign -ErrorAction SilentlyContinue).Count -gt 0
$app = New-Object -ComObject "%s"
$null = $app.DoScript("%s", 1246973031)
if (-not $was) { $app.Quit(1852776480) }
''' % (progid, jsx.replace("\\", "/"))
    subprocess.check_call(["powershell", "-NoProfile", "-Command", ps])
