# Third-Party Notices

`PumiMask` (`0.1.0rc1`) is licensed under the **Open Software License v. 2.1 (`OSL-2.1`)**, preserving the upstream license terms in [LICENSE](LICENSE) verbatim.

## Upstream Software

- **Dfam-consortium/RepeatMasker**
  - Upstream tag: `v4.2.6`
  - Pinned commit: `74d2b41c9f2378773e7d42c7f7aac88f7f8df840`
  - Upstream repository: `https://github.com/Dfam-consortium/RepeatMasker`
  - Copyright: Copyright (C) University of Washington 1996-1999 (Arian Smit, Philip Green, Colin Wilson); Copyright (C) Arian Smit 2000-2001; Copyright (C) Institute for Systems Biology 2002-2026 (Arian Smit, Robert Hubley)
  - License: Open Software License v. 2.1 (`OSL-2.1`)
  - Citation: Smit, AFA, Hubley, R. & Green, P. *RepeatMasker Open-4.0*, `http://www.repeatmasker.org`.

## External Runtime Engines (Not Vendored)

- **Dfam-consortium/RMBlast** (`3.1.0`, `CC0-1.0` Rust port, or NCBI `rmblastn 2.x`, U.S. Government Public Domain): invoked as an external process via `RMBlastSearchEngine.pm` or `NCBIBlastSearchEngine.pm`.
- **TRF / TollerTR** (optional when `-nolow` is specified): invoked as an external process for tandem and low-complexity repeat masking.
- **FamDB** (optional when `-lib` is specified): invoked externally for Dfam species-based repeat library extraction.
