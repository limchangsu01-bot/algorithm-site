"""Inside-container test runner. Reads /work/testcases.json, runs ./sol
against each, writes /work/result.json with the verdict."""
import json
import resource
import subprocess
import time
from pathlib import Path

WORK = Path("/work")

testcases = json.loads((WORK / "testcases.json").read_text())
limits = json.loads((WORK / "limits.json").read_text())
time_limit_s = limits["time_limit_ms"] / 1000.0
mem_limit_kb = limits["memory_limit_mb"] * 1024

cases = []
overall = "AC"


def normalize(s: str) -> str:
    """Trailing whitespace per line, trailing blank lines — all ignored."""
    return "\n".join(line.rstrip() for line in s.rstrip().splitlines())


def set_limits():
    # Hard memory cap inside child process (RLIMIT_AS in bytes)
    resource.setrlimit(resource.RLIMIT_AS, (mem_limit_kb * 1024, mem_limit_kb * 1024))


for idx, tc in enumerate(testcases):
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            ["./sol"],
            input=tc["input"],
            capture_output=True,
            text=True,
            timeout=time_limit_s,
            preexec_fn=set_limits,
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
    except subprocess.TimeoutExpired:
        cases.append({"idx": idx, "verdict": "TLE", "runtime_ms": int(time_limit_s * 1000)})
        if overall == "AC":
            overall = "TLE"
        continue

    if proc.returncode != 0:
        stderr = proc.stderr or ""
        # OOM signal codes OR C++ bad_alloc from RLIMIT_AS
        oom_signal = proc.returncode in (137, -9)
        oom_msg = ("bad_alloc" in stderr) or ("out of memory" in stderr.lower())
        verdict = "MLE" if (oom_signal or oom_msg) else "RE"
        cases.append({
            "idx": idx, "verdict": verdict, "runtime_ms": elapsed_ms,
            "stderr": stderr[:1000],
        })
        if overall == "AC":
            overall = verdict
        continue

    if normalize(proc.stdout) == normalize(tc["output"]):
        cases.append({"idx": idx, "verdict": "AC", "runtime_ms": elapsed_ms})
    else:
        cases.append({
            "idx": idx, "verdict": "WA", "runtime_ms": elapsed_ms,
            "got": proc.stdout[:500], "expected": tc["output"][:500],
        })
        if overall == "AC":
            overall = "WA"

max_runtime = max((c.get("runtime_ms", 0) for c in cases), default=0)

(WORK / "result.json").write_text(json.dumps({
    "verdict": overall,
    "runtime_ms": max_runtime,
    "cases": cases,
}))
