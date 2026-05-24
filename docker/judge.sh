#!/bin/bash
# Runs inside the gcc container. Inputs are mounted at /work:
#   /work/main.cpp        — user's submitted source
#   /work/testcases.json  — [{"input": "...", "output": "..."}]
#   /work/limits.json     — {"time_limit_ms": 2000, "memory_limit_mb": 256}
# Writes /work/result.json with the verdict.

set -u

cd /work

# --- compile ---
g++ -O2 -std=c++17 -static -o sol main.cpp 2> compile.err
COMPILE_RC=$?
if [ $COMPILE_RC -ne 0 ]; then
    python3 -c "
import json
err = open('compile.err').read()[:4000]
json.dump({'verdict': 'CE', 'compile_error': err, 'cases': []}, open('result.json','w'))
"
    exit 0
fi

# --- run all testcases ---
python3 /judge/runner.py
