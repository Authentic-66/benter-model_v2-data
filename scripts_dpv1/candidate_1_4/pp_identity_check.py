"""1.4: check the suffix-aware candidate PP parser against the live one (read-only).

  python -I pp_identity_check.py <out dir> [PP files ...]   (default: every Delta Downs PP file)

Each PP file's text is extracted once and fed to both parse_pp_file()s. The outputs must
be identical except, for a horse whose name line carries a country suffix, horse_name
gains " (CC)" and the new horse_country field is set (None everywhere else). Any other
difference fails the check. For EVERY horse it compares the horse id a card load would
resolve (live parser + live DB vs candidate parser + scratch DB; read-only), and for the
suffix horses it reports which row each key finds in each DB.
The default (every DED PP file) grows with each card. The 1,963/1,963 acceptance set is
the 24 cards through ded1121y.pdf: pass those paths explicitly. Cards loaded after the
scratch copy (24 Nov 08:15) show live-only new horses as LOST/DIFFERENT, not as errors.
Since 2026-11-27 the candidate side resolves through horse_resolve_cand.resolve() (exact key,
then the flagged suffix fallback); every fallback decision goes to <out>/suffix_fallback.jsonl.
Writes <out>/pp_identity_check.csv (one row per suffix horse) and prints a summary.
"""
import csv, importlib.util, json, os, sqlite3, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
ROOT = DPV1.parent
sys.path.insert(0, str(DPV1)); sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
LIVE_DB = ROOT / "scripts" / "racing_full.db"
SCRATCH_DB = Path(os.environ.get("PP_SCRATCH_DB", "D:/Benter Model_v2 Data/scratch_1_4/feeder_cand_022.db"))  # override: the wide DB (step 5)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


live = _load("bpp_live", DPV1 / "brisnet_pp_parser.py")
cand = _load("bpp_cand", HERE / "brisnet_pp_parser_cand.py")
from equibase_pdf_parser import normalize_name  # noqa: E402  (the corpus key)
sys.path.insert(0, str(HERE))
from horse_resolve_cand import resolve  # noqa: E402
READ = live.extract_text  # the real reader, kept before each file patches both parsers

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
files = [Path(p) for p in sys.argv[2:]] or sorted((ROOT / "Delta Downs" / "ded-pps-files").glob("*.pdf"))
dbs = {"live": sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True),
       "scratch": sqlite3.connect(f"file:{SCRATCH_DB}?mode=ro", uri=True)}


def lookup(db, key):
    r = dbs[db].execute("SELECT id, name FROM horses WHERE normalized_name=?", (key,)).fetchone()
    if not r:
        return "", "", 0
    n = dbs[db].execute("SELECT COUNT(*) FROM entries WHERE horse_id=? AND finish_pos IS NOT NULL", (r[0],)).fetchone()[0]
    return r[0], r[1], n


from collections import Counter  # noqa: E402
rows, bad, n_h, n_files, ident, lost = [], [], 0, 0, Counter(), []
fb_log = open(out / "suffix_fallback.jsonl", "w", encoding="utf-8"); methods = Counter()
for f in files:
    text = READ(f, None)
    live.extract_text = cand.extract_text = lambda *_a, _t=text, **_k: _t
    a, b = live.parse_pp_file(f), cand.parse_pp_file(f)
    a.pop("path", None); b.pop("path", None)
    n_files += 1
    if a.get("error") or b.get("error"):
        bad.append((f.name, "parse error", a.get("error"), b.get("error"))); continue
    if len(a["races"]) != len(b["races"]) or {k: v for k, v in a.items() if k != "races"} != {k: v for k, v in b.items() if k != "races"}:
        bad.append((f.name, "file-level")); continue
    for ra, rb in zip(a["races"], b["races"]):
        if {k: v for k, v in ra.items() if k != "horses"} != {k: v for k, v in rb.items() if k != "horses"} or len(ra["horses"]) != len(rb["horses"]):
            bad.append((f.name, ra.get("race_num"), "race-level")); continue
        for ha, hb in zip(ra["horses"], rb["horses"]):
            n_h += 1
            cc = hb.get("horse_country")
            hb2 = dict(hb); hb2.pop("horse_country", None)
            if cc:
                if hb2.get("horse_name") != f"{ha['horse_name']} ({cc})":
                    bad.append((f.name, ra["race_num"], ha["program_num"], "name")); continue
                hb2["horse_name"] = ha["horse_name"]
            if json.dumps(ha, sort_keys=True, default=str) != json.dumps(hb2, sort_keys=True, default=str):
                bad.append((f.name, ra["race_num"], ha["program_num"], "other fields")); continue
            # card-load identity: the horse id the live load resolves (live parser,
            # live DB) vs the one the candidate resolves (candidate parser, scratch DB;
            # horse ids carry over from the live copy)
            lid = lookup("live", normalize_name(ha["horse_name"]))[0]
            cid, meth, rec = resolve(dbs["scratch"], hb["horse_name"], hb.get("horse_country"), hb.get("sire"))
            cid = "" if cid is None else cid
            methods[meth] += 1
            if rec:
                rec.update(file=f.name, race=ra["race_num"], pgm=ha["program_num"], live_id=lid)
                fb_log.write(json.dumps(rec, default=str) + chr(10))
            kind = ("same horse" if lid == cid and lid != "" else "new horse both ways" if lid == cid
                    else "LOST: live finds a horse, candidate none" if cid == "" else
                    "candidate finds, live none" if lid == "" else "DIFFERENT horse")
            ident[kind] += 1
            if kind not in ("same horse", "new horse both ways"):
                lost.append((f.name, ra["race_num"], ha["program_num"], hb["horse_name"], kind, lid, cid))
            if cc:
                ok, nk = normalize_name(ha["horse_name"]), normalize_name(hb["horse_name"])
                r = dict(file=f.name, race=ra["race_num"], pgm=ha["program_num"], pp_name_live=ha["horse_name"],
                         pp_name_cand=hb["horse_name"], key_live=ok, key_cand=nk)
                for db in dbs:
                    for tag, k in (("old", ok), ("new", nk)):
                        hid, nm, st = lookup(db, k)
                        r[f"{db}_{tag}_horse"] = f"{hid} {nm}".strip(); r[f"{db}_{tag}_starts"] = st
                rows.append(r)

with open(out / "pp_identity_check.csv", "w", newline="", encoding="utf-8") as fh:
    if rows:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"PP files {n_files}, horses {n_h}, with a country suffix {len(rows)}, other differences {len(bad)}")
print("card-load horse resolution, live vs candidate:", dict(ident))
print("candidate resolve methods:", dict(methods))
fb_log.close()
for l in open(out / "suffix_fallback.jsonl", encoding="utf-8"):
    print("  FALLBACK", l.strip())
for x in lost:
    print("  ", x)
for x in bad[:20]:
    print("  DIFF", x)
for r in rows:
    print(f"  {r['file']} R{r['race']} #{r['pgm']} {r['pp_name_cand']}: live DB old->{r['live_old_horse'] or '-'} ({r['live_old_starts']}) "
          f"| scratch old->{r['scratch_old_horse'] or '-'} ({r['scratch_old_starts']}) new->{r['scratch_new_horse'] or '-'} ({r['scratch_new_starts']})")
sys.exit(1 if bad else 0)
