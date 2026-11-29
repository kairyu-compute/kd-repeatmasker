# PumiMask 0.1.0rc1

`PumiMask` is the Kairyu Compute `Canidae` repeat-masking distribution of `Dfam-consortium/RepeatMasker v4.2.6` (pinned upstream commit `74d2b41c9f2378773e7d42c7f7aac88f7f8df840`, licensed under the Open Software License v2.1 in [LICENSE](LICENSE)).

## What PumiMask adds on top of RepeatMasker v4.2.6

1. **Zero-configure `pumimask` CLI front end**: automatically resolves `RMBlast` (`PUMIMASK_RMBLASTN`, `PUMIMASK_RMBLAST_DIR`, `RMBLAST_DIR`, or `PATH`, supporting classic C++ `rmblastn 2.x`, Dfam Rust `RMBlast 3.1.0`, and Kairyu patched `rmblastn-patched`), `TRF`/`TollerTR` (`PUMIMASK_TRF_PRGM`, `TRF_PRGM`, or `PATH`), and unconfigured `FamDB` paths for `-lib` runs without requiring interactive `./configure`.
2. **Advisory `--memory-budget <SIZE>` planning**: computes safe `-pa` worker count, `-frag` chunk size, and per-worker `RMBlast` `-num_threads` (`PUMIMASK_RMBLAST_THREADS`) for `8 GiB`, `16 GiB`, and `32 GiB` hosts while leaving explicit user flags intact.
3. **Environment diagnostics (`pumimask --doctor`)**: verifies Perl, `RepeatMaskerConfig.pm`, `RMBlast` binary version and patch capability, `TRF`/`TollerTR` availability, `FamDB` status, and host CPU/RAM.
4. **Clean side-by-side installation**: `make install PREFIX=/path` installs under `PREFIX/share/pumimask` and links only `PREFIX/bin/pumimask`, leaving any existing `RepeatMasker` installation untouched.

## Quick start

```bash
# Check environment and detected engines
./pumimask --doctor

# Inspect the Advisory resource plan for a 16 GiB machine
./pumimask --memory-budget 16G --budget-plan -lib repeats.fa

# Mask a genome with a custom TE library using RMBlast
./pumimask --memory-budget 16G -lib repeats.fa -nolow -no_is -dir out_dir genome.fa
```

## Upstream attribution and license

`PumiMask` is a derivative work of `RepeatMasker` developed by Arian Smit, Robert Hubley, and Philip Green (Institute for Systems Biology / Dfam Consortium). All upstream scripts, Perl modules, substitution matrices, and `LICENSE` are preserved under the Open Software License v2.1 (`OSL-2.1`). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for details.
