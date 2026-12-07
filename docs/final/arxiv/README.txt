JengaLab - arXiv LaTeX source package

Title: What Does a Friction Probe Identify? A Measurement-Validity Audit of Contact-Rich Simulation
Author: Meng Xiang
Affiliation: East China University of Science and Technology

Contents:
- main.tex
- references.bib
- main.bbl (pre-built bibliography)
- figures/fig01_measurement_framework.pdf
- figures/fig02_contact_mechanism.pdf
- figures/fig03_measurement_regimes.pdf
- figures/fig04_simulation_environment.pdf
- figures/fig05_measurement_pipeline.pdf
- figures/fig06_mixing_task_safety.pdf
- figures/fig07_graph_identifiability.pdf
- figures/fig08_practical_identifiability.pdf
- figures/fig09_cone_scalar.pdf
- figures/fig10_phase5_generalization_dropout.pdf
- figures/fig11_phase6_noise_coverage.pdf
- figures/fig12_decision_relevance.pdf

Compile from this directory with pdfLaTeX:
  pdflatex main.tex
  bibtex main
  pdflatex main.tex
  pdflatex main.tex

The package uses only relative paths and standard TeX Live packages.
No compiled PDF, auxiliary files, logs, custom style files, or absolute paths are included.
