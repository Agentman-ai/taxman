"""Draws docs/images/benchmark-2025.svg (and .png if cairosvg is installed).
The numbers are typed in from evals/2025/results/scorecard-2025.md; update both together."""
import os
OUT=os.path.join(os.path.dirname(__file__),"..","docs","images","benchmark-2025")
rows=[
 ("Regression suite","133 complete sample returns, frozen by hash","133/133",1.0,"reproduce exactly (taxman verify: 0 differ)"),
 ("IRS e-file test scenarios","ATS 8, 12, 13: 52 Form 1040 lines","38/52",38/52,"match the IRS; the other 14 are errors in the IRS drafts, documented"),
 ("PolicyEngine-US","Independent open-source engine, 130 households","126/127",126/127,"AGI within $1; tax within $6 on 120/122 (IRS tax-table bands)"),
 ("TurboTax 2025 Desktop","4 returns entered line by line","2/4",0.5,"match every line; 2 differ only on QBI (TurboTax skips a 2025 step)"),
 ("IRS worked examples","Pub. 970 Bill and Jane, as full returns","6/6",1.0,"match every figure the publication prints"),
 ("Unit tests","Hand-worked from the rule each one tests","740/740",1.0,"pass"),
]
W=1200; top=150; rh=92; H=top+rh*len(rows)+70
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">',
 f'<rect width="{W}" height="{H}" rx="16" fill="#ffffff"/>',
 f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="#d0d7de"/>',
 '<text x="48" y="64" font-size="30" font-weight="700" fill="#1f2328">Taxman benchmark, tax year 2025</text>',
 '<text x="48" y="98" font-size="17" fill="#59636e">Tax year 2025 federal return. Every result is reproducible from evals/2025 in this repo.</text>',
 f'<line x1="48" y1="{top-14}" x2="{W-48}" y2="{top-14}" stroke="#d0d7de"/>',
 f'<text x="48" y="{top-24}" font-size="13" font-weight="600" fill="#59636e" letter-spacing="1">CHECK</text>',
 f'<text x="500" y="{top-24}" font-size="13" font-weight="600" fill="#59636e" letter-spacing="1">RESULT</text>']
for i,(name,sub,big,frac,note) in enumerate(rows):
    y=top+i*rh
    if i%2==0: o.append(f'<rect x="24" y="{y-4}" width="{W-48}" height="{rh-4}" rx="8" fill="#f6f8fa"/>')
    o.append(f'<text x="48" y="{y+34}" font-size="20" font-weight="600" fill="#1f2328">{name}</text>')
    o.append(f'<text x="48" y="{y+62}" font-size="15" fill="#59636e">{sub}</text>')
    o.append(f'<text x="500" y="{y+40}" font-size="30" font-weight="700" fill="#1a7f37">{big}</text>')
    bx,bw=650,500
    o.append(f'<rect x="{bx}" y="{y+22}" width="{bw}" height="12" rx="6" fill="#d8dee4"/>')
    o.append(f'<rect x="{bx}" y="{y+22}" width="{bw*frac:.1f}" height="12" rx="6" fill="#2da44e"/>')
    o.append(f'<text x="{bx}" y="{y+62}" font-size="15" fill="#1f2328">{note.replace("&","&amp;")}</text>')
o.append(f'<text x="48" y="{H-32}" font-size="14" fill="#59636e">Run 2026-12-06 · PolicyEngine-US 2.154.1 · Details and every explained difference: evals/2025/results/scorecard-2025.md</text>')
o.append('</svg>')
open(OUT+'.svg','w').write('\n'.join(o))

try:
    import cairosvg
    cairosvg.svg2png(url=OUT+'.svg', write_to=OUT+'.png', output_width=2400)
except ImportError:
    print('cairosvg not installed: wrote the SVG only')
