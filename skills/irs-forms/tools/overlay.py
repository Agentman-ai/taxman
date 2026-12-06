"""Render a blank IRS PDF with each text field showing its mapped line (or its field name), to check a map by eye.
python overlay.py form.pdf out_prefix [maps.json form_key]"""
import json, sys, subprocess, os
from pypdf import PdfReader, PdfWriter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
def main(pdf, out, mp=None):
    lab = {f["name"]: f["ln"] for f in geo.label(pdf) if f["type"] == "/Tx"}
    if mp:
        lab = {v: k for k, v in mp.get("lines", {}).items() if isinstance(v, str)}
    w = PdfWriter(clone_from=PdfReader(pdf))
    for page in w.pages:
        names = [str((a.get_object().get("/T") or a.get_object().get("/Parent", {}).get("/T", ""))) for a in page.get("/Annots") or []]
        vals = {n: "L" + lab[n] for n in names if lab.get(n)}
        if vals: w.update_page_form_field_values(page, vals, auto_regenerate=False)
    w.set_need_appearances_writer(True)
    tmp = out + ".tmp.pdf"; w.write(open(tmp, "wb"))
    subprocess.run(["qpdf", "--generate-appearances", "--flatten-annotations=all", tmp, out + ".flat.pdf"], check=True)
    subprocess.run(["pdftoppm", "-r", "70", "-png", out + ".flat.pdf", out], check=True)
if __name__ == "__main__":
    mp = json.load(open(sys.argv[3]))["forms"][sys.argv[4]] if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], mp)
