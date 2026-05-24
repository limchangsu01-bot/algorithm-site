"""Host-side wrapper around the `algo-judge` Docker image.

The container reads /work/{main.cpp,testcases.json,limits.json} from a
bind-mounted tmpdir and writes /work/result.json. We never expose the
host filesystem or network to user code.
"""
from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path
from typing import Any

IMAGE_TAG = "algo-judge:latest"


class SandboxError(RuntimeError):
    """Docker invocation failed (not the user's fault)."""


async def run_submission(
    *,
    source_cpp: str,
    testcases: list[dict],
    time_limit_ms: int,
    memory_limit_mb: int,
) -> dict[str, Any]:
    """Compile and run `source_cpp` against `testcases` in an isolated container.

    Returns a dict like:
        {"verdict": "AC", "runtime_ms": 123, "cases": [...]}
    or  {"verdict": "CE", "compile_error": "...", "cases": []}
    """
    with tempfile.TemporaryDirectory(prefix="algo-judge-") as tmp:
        work = Path(tmp)
        (work / "main.cpp").write_text(source_cpp)
        (work / "testcases.json").write_text(json.dumps(testcases))
        (work / "limits.json").write_text(json.dumps({
            "time_limit_ms": time_limit_ms,
            "memory_limit_mb": memory_limit_mb,
        }))

        # Outer kill switch: never let a single container run > N seconds
        # even if the user's code finds some way to defeat the inner timeout.
        outer_timeout_s = (time_limit_ms / 1000 * (len(testcases) + 2)) + 15

        argv = [
            "docker", "run", "--rm",
            "--network=none",
            f"--memory={memory_limit_mb}m",
            f"--memory-swap={memory_limit_mb}m",
            "--cpus=1.0",
            "--pids-limit=64",
            "-v", f"{work}:/work",
            IMAGE_TAG,
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=outer_timeout_s
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                raise SandboxError(
                    f"container hung beyond {outer_timeout_s:.0f}s outer kill switch"
                )
        except FileNotFoundError as e:
            raise SandboxError("docker CLI not found on PATH") from e

        if proc.returncode != 0:
            raise SandboxError(
                f"docker exited {proc.returncode}: "
                f"{stderr.decode(errors='replace')[:500]}"
            )

        result_path = work / "result.json"
        if not result_path.exists():
            raise SandboxError(
                "container produced no result.json — "
                f"stdout={stdout.decode(errors='replace')[:300]} "
                f"stderr={stderr.decode(errors='replace')[:300]}"
            )

        return json.loads(result_path.read_text())
