"""One-off: put the speed reader (candidate_speed_fix/pp_speed_fix.py) into the live parser. Run once from scripts_dpv1."""
p = 'brisnet_pp_parser.py'
raw = open(p, 'rb').read()
crlf = b'\r\n' in raw
s = raw.decode('utf-8').replace('\r\n', '\n')


def sub(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a)
    s = s.replace(a, b)


BLOCK = '''# ---------------------------------------------------------------------------
# Speed figures by position (live 2026-12-01; PHASE_6E_LOGGING.md,
# "Live maintenance release 2026-12-01"; proof in candidate_speed_fix/)
#
# The text rule in extract_speed_figures keeps the late-pace figure when SPD is
# blank or under 25, and glued post and start digits ("1 10" -> 110). In the
# PDF, SPD is its own column: bold (font PP2B), right-aligned at x ~290. With
# the switch on, each race line's figure is read from exactly that cell.
#
#   BENTER_PP_SPEED_FIX   on (default) | off (the text rule)
#
# Needs the standard reader (pdfplumber); any other reader with the switch on
# raises PPReaderError. There is no automatic fallback.
# ---------------------------------------------------------------------------
DEFAULT_PP_SPEED_FIX = "on"
_SPD_X0, _SPD_X1 = 276.0, 292.0           # 2c ends at 274, PP starts at 295
_SPD_DIST_X0, _SPD_DIST_X1 = 48.0, 69.0   # DIST column, left of the going


def pp_speed_fix_on() -> bool:
    """The speed-reader switch (``BENTER_PP_SPEED_FIX``, default on)."""
    v = (os.environ.get("BENTER_PP_SPEED_FIX") or DEFAULT_PP_SPEED_FIX)
    v = v.strip().lower()
    if v not in ("on", "off"):
        raise PPReaderError(f"BENTER_PP_SPEED_FIX={v!r}: use on or off")
    return v == "on"


def _spd_key(s):
    return re.sub(r"\\s+", "", s)


def spd_value(cell, dist):
    """The figure in one SPD cell, or None. A minus figure is none (Brisnet
    prints no lifetime best for it). A race whose distance is printed in yards
    (three superscript digits, no furlongs: 870y, 1000y) carries a figure on
    another scale that the PP's own lifetime best leaves out: none too."""
    sup = "[" + re.escape("".join(_SUP_DIGITS)) + "]"
    if not re.search(r"\\d", dist) and len(re.findall(sup, dist)) >= 3:
        return None
    if re.fullmatch(r"[0-9]{1,3}", cell) and 1 <= int(cell) <= 130:
        return int(cell)
    return None


def read_spd_cells(path) -> dict:
    """``{race line without spaces: [SPD cell, distance cell]}`` from the same
    left-crop lines the horse blocks come from. One text with two different
    cells is ``"conflict"``."""
    import pdfplumber
    out = {}
    with pdfplumber.open(Path(path)) as pdf:
        for page in pdf.pages:
            left = page.crop((0, 0, page.width * 0.52, page.height))
            for ln in left.extract_text_lines(return_chars=True, strip=False):
                if _pp_line_date(ln["text"]) is None:
                    continue
                ch = sorted(ln["chars"], key=lambda c: c["x0"])
                cell = "".join(c["text"] for c in ch if c["x0"] >= _SPD_X0
                               and c["x1"] <= _SPD_X1
                               and c["fontname"].endswith("PP2B")).strip()
                dist = "".join(c["text"] for c in ch
                               if _SPD_DIST_X0 <= c["x0"] < _SPD_DIST_X1).strip()
                k = _spd_key(ln["text"])
                out[k] = ([cell, dist] if k not in out or out[k] == [cell, dist]
                          else "conflict")
    return out


def spd_map(path) -> dict:
    """``{race line without spaces: figure | None | "conflict"}``."""
    return {k: (v if v == "conflict" else spd_value(*v))
            for k, v in read_spd_cells(path).items()}


# Race lines of the last parse: figure read / blank cell / line not found in
# the column read / two cells for one line. The last two should be 0.
spd_stats: dict = {}


def _speed_figures_by_position(block_lines, smap):
    races = {}
    for line in block_lines:
        d = _pp_line_date(line)
        if d is None or d in races:
            continue
        v = smap.get(_spd_key(line), "missing")
        tag = (v if v in ("missing", "conflict")
               else "blank" if v is None else "read")
        spd_stats[tag] = spd_stats.get(tag, 0) + 1
        if not isinstance(v, int):
            continue
        if '(T)' in line or _TURF_GOING_RE.search(line):
            surf = 'T'
        elif re.search(r'\\bAW\\b|Tapeta|Polytrack|All.?Weather', line):
            surf = 'AW'
        else:
            surf = 'D'
        races[d] = (v, surf)
    return [races[d] for d in sorted(races, reverse=True)]


def extract_speed_figures(block_lines, smap=None):
    """Extract Brisnet speed figures from condensed PP race lines.

    With ``smap`` (from :func:`spd_map`, the live reader) the figure comes from
    the SPD column; without it, from the text rule below (switch off).

    Figure block'''
sub('''def extract_speed_figures(block_lines):
    """Extract Brisnet speed figures from condensed PP race lines.

    Figure block''', BLOCK)
sub('''    date (extracted text repeats some lines). surface is 'T', 'AW', 'D'.
    """
    races = {}
''', '''    date (extracted text repeats some lines). surface is 'T', 'AW', 'D'.
    """
    if smap is not None:
        return _speed_figures_by_position(block_lines, smap)
    races = {}
''')
sub("def extract_form_trajectory(block_lines, race_date, page_lines=None):",
    "def extract_form_trajectory(block_lines, race_date, page_lines=None, smap=None):")
sub("spd_pairs = extract_speed_figures(block_lines)", "spd_pairs = extract_speed_figures(block_lines, smap)")
sub("def parse_brisnet(text, track_code='GP', race_date=None, header_boxes=None):",
    "def parse_brisnet(text, track_code='GP', race_date=None, header_boxes=None,\n                  smap=None):")
sub("extract_form_trajectory(block, race_date, lines)", "extract_form_trajectory(block, race_date, lines, smap)")
sub("spd_figs   = extract_speed_figures(block)  #", "spd_figs   = extract_speed_figures(block, smap)  #")
sub('''        return out
    try:
        text = extract_text(path, reader if''', '''        return out
    by_position = pp_speed_fix_on()
    if by_position and reader != "pdfplumber":
        raise PPReaderError(
            f"the speed reader needs the standard reader (pdfplumber), not "
            f"{reader!r}. Unset BENTER_PP_READER, or set BENTER_PP_SPEED_FIX=off "
            f"for the old text rule. There is no automatic fallback.")
    try:
        text = extract_text(path, reader if''')
sub('''        races = parse_brisnet(text, track, race_date, header_boxes=boxes)
''', '''        smap = spd_map(path) if by_position else None
        spd_stats.clear()
        races = parse_brisnet(text, track, race_date, header_boxes=boxes,
                              smap=smap)
        if spd_stats.get("missing") or spd_stats.get("conflict"):
            print(f"WARNING: {path.name}: speed reader could not place some "
                  f"race lines {dict(spd_stats)}; their figures are blank",
                  file=sys.stderr)
''')
open(p, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
print("edited, crlf", crlf)
