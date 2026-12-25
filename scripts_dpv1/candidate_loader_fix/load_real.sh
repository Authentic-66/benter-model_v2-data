#!/bin/bash
# 12/25: the real 21-chart load. Gates first; any failure stops before the next write.
set -e
cd "D:/Benter Model_v2 Data/benter-model_v2-data"
export PYTHONIOENCODING=utf-8 BENTER_NAME_MATCH_LOG="D:/Benter Model_v2 Data/scratch_loader_fix/name_match_log.jsonl"
SB="D:/Benter Model_v2 Data/scratch_loader_fix/sb"; R=scripts_dpv1/candidate_loader_fix/results/applied
# Gates (rehearsal integrity, post-load build, live/shadow = backups, archive.db backup) passed 09:46; the first
# load attempt then stopped with nothing loaded because the rehearsal's _inbox_sandbox was still in the repo.
[ ! -e _inbox_sandbox ]
for f in scripts/racing_full.db ../shadow/shadow.db ../scratch_archive_impact/archive.db; do cmp "$f" "$f.pre-loaderfix1225.bak"; done; echo "all three DBs = backups"
mv ../hand_downloads/hand_list.csv ../hand_downloads/hand_list.csv.hold   # its columns differ from what the script writes
trap 'mv ../hand_downloads/hand_list.csv.hold ../hand_downloads/hand_list.csv' EXIT
unset BENTER_NAME_MATCH_LOG
python scripts_dpv1/hand_downloads/process_inbox.py --execute --no-coverage > $R/load_live_scratch.txt 2>&1
echo "live-route OK $(grep -c '(live): OK' $R/load_live_scratch.txt)  scratch-route OK $(grep -c '(scratch): OK' $R/load_live_scratch.txt)  not loaded $(grep -c 'NOT LOADED' $R/load_live_scratch.txt || true)"
[ "$(grep -c '): OK' $R/load_live_scratch.txt)" = 21 ]
tr '\n' '\0' < $R/filed_paths.txt | xargs -0 python scripts_dpv1/candidate_loader_fix/load_shadow_charts.py ../shadow/shadow.db ../shadow/cache > $R/load_shadow.txt 2>&1
tail -1 $R/load_shadow.txt
