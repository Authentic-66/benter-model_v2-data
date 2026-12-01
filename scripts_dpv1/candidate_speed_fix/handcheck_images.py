"""20 changed rows (seed 20261130; 10 live DED incl. One Sure Hit 11/21, 10 pre-fix), cropped from the PP page for reading by eye."""
import logging, re, sys
from pathlib import Path
import pandas as pd, pdfplumber
from PIL import Image
logging.disable(50); sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
o = pd.read_csv(H / "results/best_speed_rows.csv"); o = o[(o.stored != o.fix) & ~(o.stored.isna() & o.fix.isna())]
a = o[o.postfix]; one = a[a.horse.eq("One Sure Hit") & a.date.eq("2026-11-21")]
s = pd.concat([one, a.drop(one.index).sample(9, random_state=20261130), o[~o.postfix].sample(10, random_state=20261130)]).reset_index(drop=True)
s.insert(0, "no", range(1, 21)); s.to_csv(H / "results/handcheck_rows.csv", index=False)
where = {x.name.lower(): x for x in ROOT.rglob("*.pdf") if "pps" in str(x.parent).lower()}
n = lambda t: re.sub(r"[^a-z0-9]", "", t.lower()); ims = []
for x in s.itertuples():
    with pdfplumber.open(where[x.pdf.lower()]) as f:
        for pg in f.pages:
            ws = pg.extract_words(); L = sorted(w["top"] for w in ws if w["text"].startswith("Life:")); done = False
            for i, t in enumerate(L):
                row = "".join(w["text"] for w in sorted((w for w in ws if abs(w["top"] - t) < 3), key=lambda w: w["x0"]))
                if re.match(r"^\d{1,2}[a-z]?" + n(x.horse), n(row)):
                    b = min(L[i + 1] - 4 if i + 1 < len(L) else pg.height, t + 260)
                    im = pg.crop((0, max(0, t - 6), pg.width, b)).to_image(resolution=130).original.convert("RGB")
                    ims.append(im); done = True; break
            if done: break
    print(x.no, x.pdf, f"R{x.race} #{x.pgm} {x.horse}: stored {x.stored} live re-read {x.live_reread} fix {x.fix} printed {x.printed}")
assert len(ims) == 20
for k in range(0, 20, 3):
    g = ims[k:k + 3]; W = max(i.width for i in g); m = Image.new("RGB", (W, sum(i.height + 8 for i in g)), "red"); y = 0
    for i in g: m.paste(i, (0, y)); y += i.height + 8
    m.save(OUT / f"hc_{k // 3}.png")
