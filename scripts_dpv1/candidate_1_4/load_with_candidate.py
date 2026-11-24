"""1.4: run scripts/db_loader.py with the CANDIDATE parser, on a scratch DB only.

The candidate parser (equibase_pdf_parser_cand.py, 0.2.2-cand1.4) is installed as
the module `equibase_pdf_parser` before db_loader is imported, so db_loader's
own code is used unchanged. Refuses the live DB path.

  python -I load_with_candidate.py pipeline --db <scratch.db> --schema scripts/db_schema.sql \
      --pdf-dir <dir> --cache <NEW cache dir> [--resume]

Use a NEW cache directory: db_loader reuses a cached JSON when the PDF's sha256
matches and does not check parser_version, so a cache written by the live
parser (0.1.0) would bypass the candidate's fixes.
"""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIVE_DB = (ROOT / "scripts" / "racing_full.db").resolve()

if "--db" not in sys.argv:
    sys.exit("--db is required")
db = Path(sys.argv[sys.argv.index("--db") + 1]).resolve()
if db == LIVE_DB or db.name == "racing_full.db":
    sys.exit(f"refused: {db} is the live DB (or named like it); use a scratch copy")
if "--cache" in sys.argv:
    cache = Path(sys.argv[sys.argv.index("--cache") + 1])
    for f in list(cache.glob("*.json"))[:50] if cache.exists() else []:
        v = json.loads(f.read_text(encoding="utf-8")).get("parser_version")
        if v != "0.2.2-cand1.4":
            sys.exit(f"refused: cache {cache} holds parser_version {v!r} JSONs ({f.name}); use a new cache dir")

spec = importlib.util.spec_from_file_location("equibase_pdf_parser", HERE / "equibase_pdf_parser_cand.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["equibase_pdf_parser"] = mod
spec.loader.exec_module(mod)
assert mod.PARSER_VERSION == "0.2.2-cand1.4"
sys.path.insert(0, str(ROOT / "scripts"))
import db_loader  # noqa: E402  (imports the candidate via sys.modules)
assert db_loader.parser is mod

# 1.4 horse identity (Doug, 11/23): the country-of-foaling suffix is part of a
# horse's identity. db_loader keys horses on normalize_name(name) with the suffix
# already stripped, so "Never Walk Alone" (USA) and "Neverwalkalone (BRZ)" shared
# one key. Here the suffix is put back on the name before the lookup, so the key
# becomes "neverwalkalonebrz" and the stored name "Neverwalkalone (BRZ)". Only
# horses: sires/dams and the winner-pedigree match are unchanged.
_orig_get_or_create_horse = db_loader.get_or_create_horse
sys.path.insert(0, str(HERE))
from horse_identity import horse_name_with_country  # noqa: E402


def _cand_get_or_create_horse(conn, name, country=None, **kw):
    return _orig_get_or_create_horse(conn, horse_name_with_country(name, country), country, **kw)


db_loader.get_or_create_horse = _cand_get_or_create_horse

# The track code and date come from the FILE NAME; a renamed copy falls back to the
# first two letters of the header (step 2, 11/23: "RE", "PR", "CH", ...). Refuse that.
if "--pdf-dir" in sys.argv:
    bad = [p.name for p in Path(sys.argv[sys.argv.index("--pdf-dir") + 1]).rglob("*.pdf")
           if not (fi := mod.parse_filename(p)).track_code or not fi.date_iso]
    if bad:
        sys.exit(f"refused: {len(bad)} PDF names give no track code/date (e.g. {bad[:3]}); keep Equibase names")

if __name__ == "__main__":
    sys.exit(db_loader.main(sys.argv[1:]))
