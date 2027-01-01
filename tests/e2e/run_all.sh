#!/bin/bash
# Runs every end-to-end suite and the unit tests, and records which routes, tools and interface functions they reach.
#   sudo apt-get install socat inetutils-telnetd xvfb x11-utils xauth zsh vim nano less mc tmux && bash tests/e2e/run_all.sh OUT_FOLDER [suite ...]
cd "$(dirname "$0")/../.." || exit 1
OUT=${1:-/tmp/dvsynq_all}; shift
ALL="slim_sweep dvsynq_sweep ui_sweep complete_sweep brain_tools_sweep ai_helpers_sweep chat_sweep aiswitch_sweep future_sweep devops_sweep help_sweep mopcheck_sweep capture_sweep keys_sweep export_sweep features_130_sweep security_sweep tunnel_import_sweep tunnel_matrix_sweep superputty_sweep putty_options_sweep rag_sweep npp_ocr_sweep realdata_sweep realuse_sweep realguard_sweep files_sweep icons_sweep motion_sweep random_sweep tabs_sweep checks_sweep hover_sweep"
mkdir -p "$OUT"; rm -f "$OUT/summary.txt"; [ $# = 0 ] && rm -rf "$OUT/trace"
export HOME; HOME=$(mktemp -d); mkdir "$HOME/Documents" "$HOME/Downloads"          # pictures show no folders of this PC
for s in ${@:-$ALL}; do
  sudo bash tests/e2e/setup_sshd.sh >/dev/null 2>&1
  PYTHONPATH=tests/e2e/trace DVSYNQ_TRACE="$OUT/trace" timeout 1500 python3 "tests/e2e/$s.py" --out "$OUT/$s" > "$OUT/$s.log" 2>&1
  echo "$s exit=$? $(grep -oE "\{'PASS'.*" "$OUT/$s.log" | tail -1 | cut -c1-90)" | tee -a "$OUT/summary.txt"
done
[ $# = 0 ] && { timeout 900 python3 -m pytest -q tests > "$OUT/unit.log" 2>&1; echo "unit: $(tail -1 "$OUT/unit.log")" | tee -a "$OUT/summary.txt"; }
echo DONE | tee -a "$OUT/summary.txt"
