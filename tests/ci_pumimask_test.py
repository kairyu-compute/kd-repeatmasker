#!/usr/bin/env python3
"""Self-contained CI and regression test suite for PumiMask 0.1.0rc2."""

from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUMIMASK = REPO_ROOT / "pumimask"
STOCK_RM = REPO_ROOT / "RepeatMasker"


def run(cmd: list[str], env: dict[str, str] | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, env=env, text=True, capture_output=True, check=check)


def revcomp(seq: str) -> str:
    return seq.translate(str.maketrans("ACGTacgt", "TGCAtgca"))[::-1]


def mutate(seq: str, rng: random.Random, rate: float = 0.05) -> str:
    bases = "ACGT"
    out = []
    for ch in seq:
        if rng.random() < rate:
            out.append(rng.choice([b for b in bases if b != ch]))
        else:
            out.append(ch)
    return "".join(out)


def build_planted_fixture(td: Path) -> tuple[Path, Path, list[dict[str, object]]]:
    """Generate a compact 120 kb synthetic contig with 12 planted diverged repeats."""
    rng = random.Random(20261129)
    bases = "ACGT"
    families = [
        ("TestRep01#SINE/Alu", 450),
        ("TestRep02#LINE/L1", 650),
        ("TestRep03#LTR/ERVK", 550),
        ("TestRep04#DNA/hAT", 500),
    ]
    lib_seqs: list[tuple[str, str]] = []
    for name, length in families:
        seq = "".join(rng.choice(bases) for _ in range(length))
        lib_seqs.append((name, seq))

    lib_path = td / "test_lib.fa"
    with lib_path.open("w", encoding="utf-8") as fh:
        for name, seq in lib_seqs:
            fh.write(f">{name}\n")
            for p in range(0, len(seq), 80):
                fh.write(seq[p : p + 80] + "\n")

    contig = [rng.choice(bases) for _ in range(120_000)]
    truth: list[dict[str, object]] = []
    for idx in range(12):
        fam_name, cons = lib_seqs[idx % len(lib_seqs)]
        pos = 4_000 + idx * 9_000
        strand = "+" if idx % 2 == 0 else "-"
        inst = mutate(cons, rng, rate=0.04 + 0.01 * (idx % 4))
        planted = inst if strand == "+" else revcomp(inst)
        contig[pos : pos + len(planted)] = list(planted)
        truth.append(
            {
                "family": fam_name.split("#", 1)[0],
                "start": pos,
                "end": pos + len(planted),
                "strand": strand,
            }
        )

    query_path = td / "test_query.fa"
    seq_str = "".join(contig)
    with query_path.open("w", encoding="utf-8") as fh:
        fh.write(">synth_chr1\n")
        for p in range(0, len(seq_str), 80):
            fh.write(seq_str[p : p + 80] + "\n")
    return lib_path, query_path, truth


def parse_rm_out(out_path: Path) -> list[dict[str, object]]:
    hits: list[dict[str, object]] = []
    lines = out_path.read_text(encoding="utf-8").splitlines()
    for line in lines[3:]:
        parts = line.split()
        if len(parts) < 11:
            continue
        hits.append(
            {
                "score": int(parts[0]),
                "start": int(parts[5]) - 1,
                "end": int(parts[6]),
                "strand": "+" if parts[8] == "+" else "-",
                "family": parts[9],
            }
        )
    return hits


def main() -> int:
    # 1. Perl syntax check on pumimask and core RepeatMasker scripts/modules
    for script in [
        "pumimask",
        "RepeatMasker",
        "ProcessRepeats",
        "RMBlastSearchEngine.pm",
        "NCBIBlastSearchEngine.pm",
        "RepeatMaskerConfig.pm",
    ]:
        p = run(["perl", "-I", str(REPO_ROOT), "-c", str(REPO_ROOT / script)])
        assert p.returncode == 0, f"perl -c failed for {script}: {p.stderr}"
    print("[PASS] Perl syntax checks (6/6)")

    # 2. --version and --help
    ver = run([str(PUMIMASK), "--version"])
    assert "PumiMask 0.1.0rc2" in ver.stdout and "RepeatMasker v4.2.6" in ver.stdout, ver.stdout
    hlp = run([str(PUMIMASK), "--help"])
    assert "--memory-budget" in hlp.stdout and "--doctor" in hlp.stdout, hlp.stdout
    print(f"[PASS] --version and --help: {ver.stdout.strip()}")

    # 3. --doctor (JSON + human)
    doc_json = run([str(PUMIMASK), "--doctor", "--json"])
    doc = json.loads(doc_json.stdout)
    assert doc["repeatmasker_config_ok"] is True, doc
    assert doc["rmblastn_found"] is True, f"rmblastn must be available for CI test: {doc}"
    assert doc["ready"] is True, doc
    doc_txt = run([str(PUMIMASK), "--doctor"])
    assert "READY" in doc_txt.stdout, doc_txt.stdout
    print(f"[PASS] --doctor READY ({doc['rmblastn_engine_kind']}, {doc['rmblastn_version']})")

    # 4. --memory-budget plans across 8G / 16G / 32G tiers
    for budget, expected_tier, expected_frag in [
        ("8G", "8GiB", 60000),
        ("16G", "16GiB", 100000),
        ("32G", "32GiB+", 200000),
    ]:
        bp = run([str(PUMIMASK), "--memory-budget", budget, "--budget-plan", "--json"])
        plan = json.loads(bp.stdout)
        assert plan["mode"] == "Advisory", plan
        assert plan["tier"] == expected_tier, plan
        assert plan["recommended_frag_bp"] == expected_frag, plan
        assert plan["recommended_pa"] >= 1 and plan["rmblast_num_threads"] >= 1, plan
    print("[PASS] --memory-budget Advisory plans (8G / 16G / 32G)")

    # 4b. Regression: kd-trf resolution on kd-only PATH and bogus --memory-budget rejection
    with tempfile.TemporaryDirectory(prefix="pumimask-kd-") as kd_tmp:
        kd_bin = Path(kd_tmp) / "bin"
        kd_bin.mkdir()
        kd_trf = kd_bin / "kd-trf"
        kd_trf.write_text("#!/bin/sh\necho kd-trf\n", encoding="utf-8")
        kd_trf.chmod(0o755)
        kd_env = dict(os.environ)
        kd_env["PATH"] = f"{kd_bin}:/usr/bin:/bin"
        kd_env.pop("PUMIMASK_TRF_PRGM", None)
        kd_env.pop("TRF_PRGM", None)
        doc_kd = json.loads(run([str(PUMIMASK), "--doctor", "--json"], env=kd_env, check=False).stdout)
        assert doc_kd["trf_found"] is True and doc_kd["trf_path"].endswith("kd-trf"), doc_kd
        bad_mb = run([str(PUMIMASK), "--memory-budget", "bogus_xyz", "--doctor"], check=False)
        assert bad_mb.returncode != 0 and "invalid --memory-budget" in bad_mb.stderr, bad_mb
    print("[PASS] kd-trf PATH resolution and bogus --memory-budget rejection")

    # 5. End-to-end masking + parity against direct RepeatMasker invocation
    with tempfile.TemporaryDirectory(prefix="pumimask-ci-") as tmp:
        td = Path(tmp)
        lib_path, query_path, truth = build_planted_fixture(td)
        out_pumi = td / "out_pumi"
        out_stock = td / "out_stock"
        out_pumi.mkdir()
        out_stock.mkdir()

        p_res = run(
            [
                str(PUMIMASK),
                "--memory-budget",
                "8G",
                "-lib",
                str(lib_path),
                "-nolow",
                "-no_is",
                "-pa",
                "1",
                "-dir",
                str(out_pumi),
                str(query_path),
            ]
        )
        assert "[PumiMask] Advisory budget=8G" in p_res.stderr, p_res.stderr

        out_file = out_pumi / "test_query.fa.out"
        tbl_file = out_pumi / "test_query.fa.tbl"
        masked_file = out_pumi / "test_query.fa.masked"
        for f in (out_file, tbl_file, masked_file):
            assert f.is_file() and f.stat().st_size > 0, f"Missing expected output {f}"

        hits = parse_rm_out(out_file)
        recalled = 0
        for t in truth:
            for h in hits:
                ov = min(int(h["end"]), int(t["end"])) - max(int(h["start"]), int(t["start"]))
                tlen = int(t["end"]) - int(t["start"])
                if ov >= 0.90 * tlen and h["family"] == t["family"] and h["strand"] == t["strand"]:
                    recalled += 1
                    break
        assert recalled == len(truth), f"Expected {len(truth)}/{len(truth)} planted repeats, got {recalled}: {hits}"

        # Compare against direct upstream RepeatMasker invocation with same engine
        rmblast_dir = str(Path(doc["rmblastn_path"]).parent)
        if Path(doc["rmblastn_path"]).name != "rmblastn":
            shim = td / "rm_shim"
            shim.mkdir()
            (shim / "rmblastn").symlink_to(doc["rmblastn_path"])
            rmblast_dir = str(shim)

        run(
            [
                "perl",
                str(STOCK_RM),
                "-e",
                "rmblast",
                "-rmblast_dir",
                rmblast_dir,
                "-famdb_dir",
                "",
                "-lib",
                str(lib_path),
                "-nolow",
                "-no_is",
                "-pa",
                "1",
                "-dir",
                str(out_stock),
                str(query_path),
            ]
        )
        stock_hits = parse_rm_out(out_stock / "test_query.fa.out")
        assert hits == stock_hits, f"PumiMask vs stock RepeatMasker diff: {hits} != {stock_hits}"
        assert (out_pumi / "test_query.fa.masked").read_text() == (
            out_stock / "test_query.fa.masked"
        ).read_text(), "Masked FASTA differs between PumiMask and stock RepeatMasker"

        # Verify side-by-side make install does not touch RepeatMasker in BINDIR
        prefix = td / "install_prefix"
        run(["make", "-C", str(REPO_ROOT), f"PREFIX={prefix}", "install"])
        assert (prefix / "bin" / "pumimask").is_file()
        assert not (prefix / "bin" / "RepeatMasker").exists()
        inst_ver = run([str(prefix / "bin" / "pumimask"), "--version"])
        assert "PumiMask 0.1.0rc2" in inst_ver.stdout

        print(f"[PASS] End-to-end masking ({recalled}/{len(truth)} planted repeats, 0 diffs vs stock RepeatMasker, side-by-side install clean)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
