#!/usr/bin/env bash
# Compares MORK_FACTOR_CACHE=0 and =1 on the same datasets.
# Run from the folder that holds MORK, newMiner and Pattern-miner-mm2.
#   REPS=3  runs per setting (default)
#   QUICK=1 skip the slow 10k depth-6 case
set -euo pipefail

ws=$PWD
export MORK_BIN=${MORK_BIN:-$ws/MORK/target/release/mork}
export MM2_TIMEOUT_SECONDS=${MM2_TIMEOUT_SECONDS:-900}
reps=${REPS:-3}
miner=$ws/newMiner/scripts/run-fixed-depth-mm2.sh
small=$ws/Pattern-miner-mm2/data/ugly-sodaDrinker.metta

[[ -x $MORK_BIN ]] || { echo "ERROR: build MORK first: $MORK_BIN" >&2; exit 1; }
grep -q MORK_FACTOR_CACHE "$miner" || { echo 'ERROR: newMiner patch is not applied' >&2; exit 1; }
grep -aq MORK_FACTOR_CACHE "$MORK_BIN" || { echo 'ERROR: this MORK build lacks the cache patch' >&2; exit 1; }

out=$ws/bench-results/$(date +%Y%m%d-%H%M%S)
mkdir -p "$out"
large=$out/soda-10k.metta
bash "$ws/newMiner/scripts/generate-soda-10k.sh" "$large" >/dev/null
sed -i '/newminer-sink-pair-support/d' "$large"

# name data size support depth variable_predicates
cases=(
  "soda59-d6 $small 3 4 6 false"
  "soda59-d7 $small 3 4 7 false"
  "soda59-d6-var $small 3 4 6 true"
  "soda10k-d5 $large 3 100 5 false"
)
[[ ${QUICK:-0} == 1 ]] || cases+=("soda10k-d6 $large 3 100 6 false")

metric() { awk -v k="$1" '$1 == k {print $2}' "$2"; }
median() { sort -n | awk '{a[NR]=$1} END {print (NR%2 ? a[(NR+1)/2] : (a[NR/2]+a[NR/2+1])/2)}'; }

echo 'case,cache,run,seconds,peak_rss_kib,evaluated_states,conjunctions' >"$out/runs.csv"
failed=0
for line in "${cases[@]}"; do
  read -r name data size support depth variable <<<"$line"
  for ((run = 1; run <= reps; run++)); do
    # Alternate the order so machine drift affects both settings alike.
    order=(0 1); ((run % 2)) || order=(1 0)
    for cache in "${order[@]}"; do
      f=$out/$name-cache$cache-run$run.metta
      echo "running $name cache=$cache run=$run"
      MORK_FACTOR_CACHE=$cache bash "$miner" "$data" "$size" "$support" "$depth" "$variable" "$f" >/dev/null
      m=${f%.metta}.metrics.tsv
      echo "$name,$cache,$run,$(metric wall_seconds "$m"),$(metric peak_rss_kib "$m"),$(metric evaluated_states "$m"),$(metric conjunctions "$m")" >>"$out/runs.csv"
      # Every run must match the first cache=0 run: patterns and supports.
      if ! cmp -s <(sort "$out/$name-cache0-run1.metta") <(sort "$f"); then
        echo "MISMATCH: $f" >&2
        failed=1
      fi
    done
  done
done

{
  printf '%-15s %10s %10s %8s %12s %12s\n' case off_s on_s faster off_rss_kib on_rss_kib
  for line in "${cases[@]}"; do
    name=${line%% *}
    for c in 0 1; do
      s[c]=$(awk -F, -v n="$name" -v c=$c '$1==n && $2==c {print $4}' "$out/runs.csv" | median)
      r[c]=$(awk -F, -v n="$name" -v c=$c '$1==n && $2==c {print $5}' "$out/runs.csv" | median)
    done
    gain=$(awk -v a="${s[0]}" -v b="${s[1]}" 'BEGIN {printf "%.0f%%", a ? 100*(a-b)/a : 0}')
    printf '%-15s %10s %10s %8s %12s %12s\n' "$name" "${s[0]}" "${s[1]}" "$gain" "${r[0]}" "${r[1]}"
  done
  if ((failed)); then
    echo 'RESULT: outputs DIFFER. Do not keep the optimization.'
  else
    echo 'RESULT: all outputs and supports are identical.'
  fi
} | tee "$out/summary.txt"
echo "Saved in $out"
exit "$failed"
