# Plant Disease Background Augmentation

CSCI-B365 project by Mohamed Gassama, Emmanuel Akanle, and Michael Bekele.

## Research question and result

Does replacing image backgrounds during PlantVillage training improve
four-class tomato disease classification when evaluated on a separate
Cropped PlantDoc test set? The experiment compares:

- **A:** RGB color and local-texture histograms with logistic regression.
- **B:** ImageNet-pretrained MobileNetV3-Small with ordinary augmentation.
- **C50 / C100:** the same CNN, with a 50% / 100% replacement probability
  for each eligible training image in each epoch.

Background replacement reduced PlantVillage grouped-holdout performance
consistently. The external PlantDoc improvement remained inconclusive:
primary C50−B mean difference **+0.0220 macro-F1** (paired 95% bootstrap
interval **[−0.0691, +0.1108]**). The study does not establish a causal
background-shortcut mechanism. The external cohort has 32 retained images
with uneven class support and unknown photo provenance; masks are imperfect,
and training used a compute-limited four-epoch budget.

## Reviewer entry points

- Final paper: [paper/main.pdf](paper/main.pdf); editable LaTeX source and
  build assets are in [paper/](paper/).
- Optional project overview: [PowerPoint](submission/final_presentation.pptx)
  and its [matching PDF](submission/final_presentation.pdf).
- Saved predictions and canonical analysis: [evidence/](evidence/).
- Frozen cohort, class mapping, terms, exclusions, grouping, and limitations:
  [DATASET_AUDIT.md](DATASET_AUDIT.md).
- Protocol, training history, locked evidence, and project limitations:
  [STATUS.md](STATUS.md).

## Quick verification

Windows PowerShell, Python 3.14, and CPU PyTorch are the tested setup.
Create the environment and run the lightweight checks:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\check_environment.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

These checks do not download training data or model weights and do not start
training. To verify the completed matched runs, checkpoints are also required:

```powershell
.\.venv\Scripts\python.exe scripts\verify_final.py --root outputs\final_matched_20261126
```

## Reproduce analysis from saved predictions

The tracked [evidence/](evidence/) directory contains the original 30
prediction CSVs, verification records, four-epoch histories and canonical
analysis. From the repository root, regenerate metrics, paired comparisons
and their report without datasets, checkpoints, training or inference:

```powershell
.\.venv\Scripts\python.exe scripts\verify_evidence.py
.\.venv\Scripts\python.exe scripts\analyze_locked_predictions.py --evidence-root evidence --skip-error-images --out outputs\analysis_reproduction
```

Compare the generated metric CSVs, confusion matrices and paired comparisons
with `evidence/outputs/locked_evaluation_20261127/analysis_final/`. The
image-panel visualization is omitted in this mode; the original canonical
panel is retained in that directory. The frozen manifest remains in
`data/manifests/`. The analysis uses fixed cohorts and four classes; it does
not select models or change locked exclusions. `evidence/SHA256SUMS` records
the SHA-256 of every tracked evidence file, relative to `evidence/`.

To reproduce the paper's generated tables and figure, use
`paper/generate_tables.py`. This stricter check also requires the local final
checkpoints and all locked prediction/configuration evidence; it refuses
changed manifest, mask-inventory, checkpoint, or prediction hashes. The
included `paper/main.pdf`, `.tex`, generated rows, bibliography, figures, and
style files can be reviewed or compiled without that evidence.

## Data sources and preparation

The frozen sources are PlantVillage revision
`7f7ecc7e1eaca78107e3affe7cb5abd9427e139a` and Cropped PlantDoc revision
`5467f6012d78d1c446145d5f582da6096f852ae8`. Dataset declarations and
citations are recorded in [DATASET_AUDIT.md](DATASET_AUDIT.md); cite Mohanty,
Hughes, and Salathé (2016) for PlantVillage and Singh et al. (2020) for
PlantDoc. The local PlantDoc license declares CC BY 4.0; the PlantVillage
dataset card declares CC BY-SA 3.0. PlantDoc images were internet-scraped,
and underlying third-party rights/provenance have not been independently
verified. These declarations are not legal advice. The labels are repository
folder labels, not independent diagnoses.

The selected raw images, mask PNGs, and full model outputs are local files
excluded from Git; they are not published in this repository. For a fresh dataset checkout,
follow the pinned-object fetch and extraction steps in
[DATASET_AUDIT.md](DATASET_AUDIT.md), then run the preparation and split
verification entry points:

```powershell
.\.venv\Scripts\python.exe scripts\extract_plantdoc.py
.\.venv\Scripts\python.exe scripts\audit_images.py
.\.venv\Scripts\python.exe scripts\freeze_manifest.py
.\.venv\Scripts\python.exe scripts\prepare_masks.py --out artifacts\mask_hull_v3_new
.\.venv\Scripts\python.exe scripts\audit_masks.py --out artifacts\mask_review_new --per-class 4
```

The final frozen manifest and its SHA-256 are in `data/manifests/`;
exclusions, duplicate decisions, grouping, and mask eligibility records are
in `data/audit/`. Do not replace these files or change exclusions in response
to external performance.
Mask preparation needs the four pinned segmented PlantVillage folders; mask
review and the training preflight both require the same unchanged inventory.

## Full retraining

Full retraining is optional and is not part of quick verification or saved
prediction analysis. It requires the complete pinned local image subset,
the v3 training-mask inventory and mask PNGs, the ImageNet V1 weights, the
CPU/GPU stack in `requirements.txt`, and several CPU hours. It writes large
checkpoints and histories that are ignored by Git. Use a fresh output root:

```powershell
.\scripts\run_final.ps1 -OutputRoot "$PWD\outputs\final_reproduction" -MaskInventory "$PWD\artifacts\mask_hull_v3_20261126"
.\.venv\Scripts\python.exe scripts\verify_final.py --root outputs\final_reproduction
```

For interrupted runs, use `-Resume` only with the same code and settings.
The evaluation exporter and locked analysis scripts are
`scripts/export_locked_predictions.py` and
`scripts/analyze_locked_predictions.py`. Never use PlantDoc for fitting,
hyperparameter selection, checkpoint selection, or training-time backgrounds.

## Paper and optional presentation generation

Regenerate the optional editable slides into a new/empty output folder
without redirecting the generator's source root:

```powershell
.\.venv\Scripts\python.exe submission\create_deliverables.py --output-dir outputs\presentation_reproduction
```

This requires the local frozen manifest, selected image files, v3 mask
example, locked analysis/predictions, and run verification record. It creates
the `.pptx`, embedded notes, standalone notes, and supporting generated
images. It does not create a PDF. With Microsoft PowerPoint installed, export
the generated deck using:

```powershell
.\scripts\export_presentation_pdf.ps1 -InputPptx outputs\presentation_reproduction\final_presentation.pptx -OutputPdf outputs\presentation_reproduction\final_presentation.pdf
```

The paper tables and figures can be regenerated and checked before compiling:

```powershell
.\.venv\Scripts\python.exe paper\generate_tables.py
Set-Location paper
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
Set-Location ..
```

The included source bundle is `submission/plant_disease_paper_source.zip`.
Its build instructions work without datasets or checkpoints because it
includes the paper's generated tables and figure.

## Artifact availability

The large `data/raw/`, `data/processed/`, `artifacts/`, and `outputs/`
directories are excluded from Git. Preserve these locally for full
reproduction; the final checkpoints are in
`outputs/final_matched_20261126/`, and the locked predictions/canonical
analysis are in `outputs/locked_evaluation_20261127/`. The selected model
backup under `backups/locked_models_20261127/` is also local and on the same
drive, so it is not protection against drive failure. No remote backup has
been made.

For this cleanup, the reviewer ZIP is
`C:\Users\bazer\Downloads\C365-reviewer-20261210.zip`; it is a local file
outside the repository, not a public download. It excludes the raw datasets
and large checkpoints but includes the saved predictions and analysis needed
for analysis regeneration. It includes only the small curated source images
needed by the presentation generator and saved error-analysis figure, not the
underlying datasets. Full retraining and checkpoint verification are not
possible from that ZIP alone.

The dated recovery archive is
`C:\Users\bazer\Downloads\C365-recovery-20261210.zip`. It is also local and on
the same C: drive as the checkout; keep another copy on a separate device or
approved storage for protection from drive failure.
