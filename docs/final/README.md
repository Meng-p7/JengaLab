# JengaLab final manuscript package

This directory contains the converged manuscript rather than a phase-by-phase narrative.

## Main files

- `paper.md` — complete manuscript draft.
- `paper.pdf` — rendered 19-page PDF with twelve figures; references start on page 18.
- `references.bib` — 20 verified references used by the manuscript.
- `artifact_manifest.md` — code, data, figure, review, and reproduction map.
- `adversarial_review.md` — final independent adversarial review.
- `reproduction_check.md` — final statistical and reproducibility verification.
- `freeze_manifest.json` — final package hashes and phase-freeze references.

## Core scientific question

**What does a friction probe identify in contact-rich simulation, and when is the identified quantity structurally identifiable, practically estimable, and decision-relevant?**

## Reproduction entry points

```powershell
.\.venv\Scripts\python.exe scripts\reproduce_final.py
```

Or run the frozen phase entries separately:

```powershell
.\.venv\Scripts\python.exe scripts\phase3_two_block_mixing.py
.\.venv\Scripts\python.exe scripts\reproduce_phase4.py
.\.venv\Scripts\python.exe scripts\reproduce_phase5.py
.\.venv\Scripts\python.exe scripts\reproduce_phase6.py
```

Phase-4/5 are frozen and independently reviewed. Phase-6 is the final measurement-noise/contact-dropout study.

## Claim boundary

The manuscript is simulation-only and limited to MuJoCo 4.1.0, one 54-block Jenga construction, top-layer long-axis probes, predominantly pyramidal cones, and synthetic measurement-noise models. It does not claim a new general friction theory, a physical saturation theorem, cross-engine validity, or a demonstrated decision benefit.
