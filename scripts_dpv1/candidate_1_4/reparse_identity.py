"""1.4 step 1: the candidate parser must give identical output to the live parser
on every chart in the live DB (read-only).

For each race_days.source_pdf in scripts/racing_full.db (opened read-only), the PDF
text is extracted once and fed to both parsers' parse_pdf(); the two dicts are
compared after dropping parser_version. Nothing is written to any DB.

Usage: python -I reparse_identity.py <out dir> [--workers N] [--limit N] [--pdf-list FILE]
Writes <out>/reparse_identity.csv (one row per chart) and prints a summary.
With --pdf-list (one "TRK<TAB>path" per line) it runs on those PDFs instead and
also writes <out>/reparse_changes.json with the per-race differences.

--base FILE compares against another parser file instead of the live one (e.g. the
previous candidate from git, for charts not in the live DB); --out-name names the CSV.
Each row also counts the candidate's races with no distance text ("notext") and how
many of those are cancelled races (the page says "Cancelled" under the race header).
Full per-chart differences, including per-entry field changes, go to
<out>/<name>_detail.jsonl (the CSV detail column is cut at 20,000 characters).
--export-entries FILE writes every candidate entry (track, date, race, pgm, horse name,
country code, finish) to a CSV, for the horse-identity rekey (1.4, 11/23).
"""
import argparse, csv, importlib.util, json, re, sqlite3, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIVE_PATH = ROOT / "scripts" / "equibase_pdf_parser.py"
CAND_PATH = Path(__file__).resolve().parent / "equibase_pdf_parser_cand.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m  # dataclasses look the module up here
    spec.loader.exec_module(m)
    return m


_P = {}


def _init(base=None):
    _P["live"] = _load("ep_live", Path(base) if base else LIVE_PATH)
    _P["cand"] = _load("ep_cand", CAND_PATH)
    _P["read"] = _P["live"]._read_pdf_text  # the one real reader (same code in both)
    import logging
    logging.disable(logging.CRITICAL)


def _strip(d):
    d = dict(d)
    d.pop("parser_version", None)
    return d


def _race_diffs(a, b):
    out = []
    ra = {r.get("race_num", i): r for i, r in enumerate(a.get("races", []))}
    rb = {r.get("race_num", i): r for i, r in enumerate(b.get("races", []))}
    for k in sorted(set(ra) | set(rb), key=str):
        x, y = ra.get(k), rb.get(k)
        if x is None or y is None:
            out.append({"race": k, "only_in": "cand" if x is None else "live"})
            continue
        f = {kk: [x.get(kk), y.get(kk)] for kk in set(x) | set(y)
             if json.dumps(x.get(kk), sort_keys=True, default=str) != json.dumps(y.get(kk), sort_keys=True, default=str)}
        if f:
            d = {"race": k, "fields": {kk: v for kk, v in f.items() if kk not in ("entries",)},
                 "entries_differ": "entries" in f}
            if "entries" in f:  # entry-level detail: (pgm, field, base, cand); pgm None = row only in one
                ea = {e.get("program_num"): e for e in x.get("entries") or []}
                eb = {e.get("program_num"): e for e in y.get("entries") or []}
                d["entry_diffs"] = []
                for p in sorted(set(ea) | set(eb), key=str):
                    u, v = ea.get(p), eb.get(p)
                    if u is None or v is None:
                        d["entry_diffs"].append([p, "_row", "absent" if u is None else "present",
                                                 "absent" if v is None else "present"])
                        continue
                    for kk in sorted(set(u) | set(v)):
                        if json.dumps(u.get(kk), sort_keys=True, default=str) != json.dumps(v.get(kk), sort_keys=True, default=str):
                            d["entry_diffs"].append([p, kk, u.get(kk), v.get(kk)])
            out.append(d)
    top = {k: [a.get(k), b.get(k)] for k in set(a) | set(b) if k != "races" and a.get(k) != b.get(k)}
    return top, out


def work(item):
    trk, src = item
    t0 = time.time()
    p = ROOT / "scripts" / src if not Path(src).is_absolute() else Path(src)
    if not p.exists():
        p = ROOT / src
    live, cand = _P["live"], _P["cand"]
    try:
        text = _P["read"](p)
    except Exception as e:  # noqa: BLE001
        return dict(track=trk, pdf=src, status="read_error", detail=repr(e)[:200], sec=round(time.time() - t0, 2))
    live._read_pdf_text = cand._read_pdf_text = lambda _p, _t=text: _t
    try:
        a = _strip(live.parse_pdf(p))
    except Exception as e:  # noqa: BLE001
        a = {"error": repr(e)[:200]}
    try:
        b = _strip(cand.parse_pdf(p))
    except Exception as e:  # noqa: BLE001
        b = {"error": repr(e)[:200]}
    same = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
    notext = [x.get("race_num") for x in b.get("races", []) if not x.get("distance_text")]
    canc, notcanc = 0, []
    for n in notext:
        m = re.search(rf"-\s*Race\s*{n}\s*\n", text)
        if m and "Cancelled" in text[m.end():m.end() + 120]:
            canc += 1
        else:
            notcanc.append(n)
    r = dict(track=trk, pdf=src, status="identical" if same else "DIFFERENT",
             races_live=len(a.get("races", [])), races_cand=len(b.get("races", [])),
             notext=len(notext), notext_cancelled=canc, notext_other=" ".join(map(str, notcanc)),
             sec=round(time.time() - t0, 2), detail="")
    r["_ents"] = [(b.get("track_code"), b.get("race_date"), x.get("race_num"), e.get("program_num"),
                   e.get("horse_name"), e.get("horse_country"), e.get("finish_pos"))
                  for x in b.get("races", []) for e in (x.get("entries") or [])]
    if not same:
        top, races = _race_diffs(a, b)
        full = json.dumps({"top": top, "races": races}, default=str)
        r["detail"] = full[:20000]
        r["_detail"] = full  # untruncated, written to <out>/<name>_detail.jsonl
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pdf-list")
    ap.add_argument("--base", help="parser file to compare against (default: the live parser)")
    ap.add_argument("--out-name", help="CSV base name (default reparse_identity / reparse_changes)")
    ap.add_argument("--export-entries", help="write every candidate entry to this CSV")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.pdf_list:
        items = [tuple(l.rstrip("\n").split("\t", 1)) for l in open(a.pdf_list, encoding="utf-8") if l.strip()]
        name = "reparse_changes"
    else:
        c = sqlite3.connect(f"file:{ROOT / 'scripts/racing_full.db'}?mode=ro", uri=True)
        items = c.execute("""SELECT t.code, rd.source_pdf FROM race_days rd JOIN tracks t ON t.id=rd.track_id
                             ORDER BY t.code, rd.race_date""").fetchall()
        c.close()
        name = "reparse_identity"
    if a.out_name:
        name = a.out_name
    if a.limit:
        items = items[:a.limit]
    t0 = time.time(); rows = []
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(a.base,)) as ex:
        for i, r in enumerate(ex.map(work, items, chunksize=4), 1):
            rows.append(r)
            if i % 250 == 0:
                print(f"{i}/{len(items)} {time.time() - t0:.0f}s different={sum(x['status'] != 'identical' for x in rows)}", flush=True)
    ents = [e for r in rows for e in r.pop("_ents", [])]
    if a.export_entries:
        with open(a.export_entries, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["track", "date", "race", "pgm", "horse_name", "country", "finish_pos"]); w.writerows(ents)
    with open(out / f"{name}_detail.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            full = r.pop("_detail", None)
            if full:
                f.write(json.dumps({"track": r["track"], "pdf": r["pdf"], "detail": json.loads(full)}) + "\n")
    with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["track", "pdf", "status", "races_live", "races_cand", "notext", "notext_cancelled", "notext_other", "sec", "detail"])
        w.writeheader(); w.writerows(rows)
    from collections import Counter
    print("charts", len(rows), "seconds", round(time.time() - t0))
    print(Counter((r["track"], r["status"]) for r in rows))


if __name__ == "__main__":
    main()
