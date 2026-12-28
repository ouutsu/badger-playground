#!/bin/bash
# Real x86-64 machine: print the processor, stop if it has no AVX2, then run what the plan file lists. Usage: bench/run.sh PLAN.
# Each line of the plan is a shell command, run from the repo's root. Exit 0 only if all of them did.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
grep -m1 'model name' /proc/cpuinfo
echo "processors: $(nproc), kernel $(uname -r | cut -d- -f1), load $(cut -d' ' -f1-3 /proc/loadavg)"
if grep -qw avx2 /proc/cpuinfo; then echo "AVX2: yes"; else echo "FAIL: no AVX2 on this machine"; exit 3; fi
for flag in bmi2 fma avx512f; do grep -qw $flag /proc/cpuinfo && echo "$flag: yes" || echo "$flag: no"; done
bad=0
while IFS= read -r line; do
  case $line in ''|\#*) continue ;; esac
  echo "=== $line"; bash -c "$line"; code=$?; echo "=== exit $code"; [ $code = 0 ] || bad=1
done < "$1"
exit $bad
