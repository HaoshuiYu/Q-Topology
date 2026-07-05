"""Sweep executor skeleton (hardened in Stage 5: process pool, retries).

Contract: given an iterable of run configs and a run function, execute every
config whose hash is not already marked done in the manifest; write the
artifact BEFORE appending the done record so a crash can only under-report.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .manifest import Manifest, config_hash


def run_pending(
    manifest: Manifest,
    configs: Iterable[dict],
    run_fn: Callable[[dict, Path], dict],
    artifact_dir: str | Path,
) -> list[dict]:
    """Run every config not yet done. run_fn(config, artifact_path) -> extra fields.

    Returns the list of records appended in this call.
    """
    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    done = manifest.completed_hashes()
    appended = []
    for cfg in configs:
        h = config_hash(cfg)
        if h in done:
            continue
        artifact_path = artifact_dir / f"{h}.npz"
        manifest.append(cfg, status="running", output_path=str(artifact_path))
        try:
            extra = run_fn(cfg, artifact_path)
        except Exception as e:  # noqa: BLE001 - record and continue the sweep
            rec = manifest.append(cfg, status="failed", extra={"error": repr(e)})
            appended.append(rec)
            continue
        rec = manifest.append(
            cfg, status="done", output_path=str(artifact_path), extra=extra
        )
        appended.append(rec)
    return appended


def run_pending_parallel(
    manifest: Manifest,
    configs: Iterable[dict],
    worker_fn: Callable[[dict, str], dict],
    artifact_dir: str | Path,
    max_workers: int,
) -> dict:
    """Parallel, resumable sweep executor (Stage 5 hardening).

    worker_fn must be a module-level (picklable) function: (config, artifact_path)
    -> extra fields. Artifacts are keyed by config hash. Completed hashes are
    skipped; the manifest is written only from this parent process, with the
    artifact on disk BEFORE its done record (a crash can only under-report).
    Failed runs are recorded and do not stop the sweep.
    """
    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    configs = list(configs)
    done = manifest.completed_hashes()
    pending = [c for c in configs if config_hash(c) not in done]
    counts = {"skipped": len(configs) - len(pending), "done": 0, "failed": 0}

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        futures = {}
        for cfg in pending:
            h = config_hash(cfg)
            path = str(artifact_dir / f"{h}.npz")
            manifest.append(cfg, status="running", output_path=path)
            futures[pool.submit(worker_fn, cfg, path)] = (cfg, path)
        for fut in as_completed(futures):
            cfg, path = futures[fut]
            try:
                extra = fut.result()
            except Exception as e:  # noqa: BLE001 - record and continue the sweep
                manifest.append(cfg, status="failed", extra={"error": repr(e)})
                counts["failed"] += 1
                continue
            manifest.append(cfg, status="done", output_path=path, extra=extra)
            counts["done"] += 1
    return counts
