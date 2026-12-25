#!/bin/bash
# 12/25: (1) 12/23 through the real shadow_card.py on a scratch copy; (2) the 21-chart load on copies. Nothing live is written.
set -e
cd "D:/Benter Model_v2 Data/benter-model_v2-data"
W="D:/Benter Model_v2 Data/scratch_loader_fix"; R=scripts_dpv1/candidate_loader_fix/results/applied
mkdir -p "$W/st" "$W/sb/cache"
cp scripts/racing_full.db.ded1223-run.bak "$W/st/shadow.db"
python scripts_dpv1/shadow/shadow_card.py card --date 2026-12-23 --shadow "$W/st/shadow.db" > $R/shadow_pipeline_2026-12-23.txt 2>&1
rm "$W/st/shadow.db"; echo shadow pipeline done
cp scripts/racing_full.db "$W/sb/live.db"; cp ../scratch_archive_impact/archive.db "$W/sb/scratch.db"
cp -r ../hand_downloads/inbox "$W/sb/inbox"
python scripts_dpv1/hand_downloads/process_inbox.py --sandbox "$W/sb" --execute --no-coverage > $R/rehearsal_live_scratch.txt 2>&1
echo live/scratch rehearsal done
cp ../shadow/shadow.db "$W/sb/shadow.db"
find _inbox_sandbox -name "*.pdf" -print0 | sort -z | xargs -0 python scripts_dpv1/candidate_loader_fix/load_shadow_charts.py "$W/sb/shadow.db" "$W/sb/cache" > $R/rehearsal_shadow.txt 2>&1
echo shadow rehearsal done
