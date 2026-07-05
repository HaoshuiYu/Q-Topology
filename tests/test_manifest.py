"""Manifest/executor contracts: stable hashing, resumable + idempotent sweeps."""

import numpy as np

from qbound.harness.executor import run_pending
from qbound.harness.manifest import Manifest, config_hash


def test_hash_key_order_invariant():
    assert config_hash({"a": 1, "b": [2, 3]}) == config_hash({"b": [2, 3], "a": 1})


def test_hash_value_sensitive():
    assert config_hash({"a": 1}) != config_hash({"a": 2})


def test_executor_skips_completed(tmp_path):
    manifest = Manifest(tmp_path / "runs.jsonl")
    configs = [{"cell": i} for i in range(3)]
    calls = []

    def run_fn(cfg, artifact_path):
        calls.append(cfg["cell"])
        np.savez(artifact_path, x=np.array([cfg["cell"]]))
        return {"n_samples": 1}

    run_pending(manifest, configs, run_fn, tmp_path / "artifacts")
    assert sorted(calls) == [0, 1, 2]

    # second invocation: everything already done -> no new work
    run_pending(manifest, configs, run_fn, tmp_path / "artifacts")
    assert sorted(calls) == [0, 1, 2]
    assert len(manifest.completed_hashes()) == 3


def test_executor_records_failures_and_continues(tmp_path):
    manifest = Manifest(tmp_path / "runs.jsonl")
    configs = [{"cell": 0}, {"cell": 1}]

    def run_fn(cfg, artifact_path):
        if cfg["cell"] == 0:
            raise ValueError("boom")
        np.savez(artifact_path, x=np.array([1]))
        return {}

    recs = run_pending(manifest, configs, run_fn, tmp_path / "artifacts")
    statuses = {r["config"]["cell"]: r["status"] for r in recs}
    assert statuses == {0: "failed", 1: "done"}
    # failed cell is retried on resume
    calls = []

    def run_fn2(cfg, artifact_path):
        calls.append(cfg["cell"])
        np.savez(artifact_path, x=np.array([1]))
        return {}

    run_pending(manifest, configs, run_fn2, tmp_path / "artifacts")
    assert calls == [0]
