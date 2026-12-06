import sys, re, json, pdfplumber
from pypdf import PdfReader
LN = re.compile(r'^(\d{1,2}[a-z]{0,2})$')
def fields(path):
    r = PdfReader(path); out = []
    for p, pg in enumerate(r.pages):
        for a in pg.get('/Annots') or []:
            a = a.get_object()
            if a.get('/Subtype') != '/Widget': continue
            par = a.get('/Parent'); par = par.get_object() if par else {}
            nm = a.get('/T') or par.get('/T'); ft = a.get('/FT') or par.get('/FT')
            x0, y0, x1, y1 = [float(v) for v in a['/Rect']]
            ap = a.get('/AP', {}).get('/N', {})
            on = [k for k in (ap.keys() if hasattr(ap, 'keys') else []) if k != '/Off']
            out.append(dict(page=p, name=str(nm), type=str(ft), rect=[x0, y0, x1, y1], on=on[0] if on else None))
    return out
def label(path):
    fl = fields(path)
    with pdfplumber.open(path) as pdf:
        for f in fl:
            pg = pdf.pages[f['page']]; H = pg.height
            x0, y0, x1, y1 = f['rect']; top, bot = H - y1, H - y0
            ws = [w for w in pg.extract_words(keep_blank_chars=False) if w['bottom'] > top - 1 and w['top'] < bot + 1]
            left = sorted([w for w in ws if w['x1'] <= x0 + 1], key=lambda w: -w['x1'])
            cy = (top + bot) / 2
            near = [w for w in pg.extract_words() if LN.match(w['text']) and x0 - 45 <= w['x1'] <= x0 + 1 and abs((w['top'] + w['bottom']) / 2 - cy) < 7]
            near.sort(key=lambda w: (0 if w['x1'] >= x0 - 20 else 1, abs((w['top'] + w['bottom']) / 2 - cy), -w['x1']))   # prefer the box label next to the field
            f['ln'] = near[0]['text'] if near else None
            f['ctx'] = ' '.join(w['text'] for w in sorted(left, key=lambda w: w['x0']))[-70:]
    return fl
if __name__ == '__main__':
    for f in label(sys.argv[1]):
        if f['type'] == '/Tx' and (len(sys.argv) < 3 or f['page'] == int(sys.argv[2])):
            print(f"{f['page']} {f['name']:10} x={f['rect'][0]:5.0f} ln={f['ln']!s:5} | {f['ctx']}")
