# Project status

Updated: 2026-12-10

## Goal and team

- Team: Mohamed Gassama, Emmanuel Akanle, Michael Bekele.
- Main question: whether PlantVillage background replacement improves
  classification on Cropped PlantDoc.
- Extension: compare 50% and 100% replacement per eligible training image
  per epoch, with C50 versus B as the primary comparison.

## Evidence inspected

- The local proposal describes a four-class tomato comparison:
  PlantVillage early blight, late blight, bacterial spot, and Septoria leaf
  spot, mapped to the corresponding Cropped PlantDoc folders.
- Proposed systems: (A) normalized color and local-binary-pattern histograms
  with logistic regression; (B) ImageNet-pretrained MobileNetV3-Small with
  standard augmentation; (C) a matched model adding background replacement.
- Proposed source revisions: PlantVillage
  `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a` and Cropped PlantDoc
  `5467f6012d78d1c446145d5f582da6096f852ae8`. The proposal reports 6,807
  candidate PlantVillage files and a November 14, 2026 audit of 39/39
  candidate PlantDoc files as decodable with distinct byte hashes. These are
  proposal-reported candidate counts, not a verified final eligible set.
- The proposal says label ambiguity, near duplicates, source-photo grouping,
  cross-dataset overlap, and final eligibility remain to be audited. It says
  no project training code, frozen splits, or model results existed when it
  was written. Dataset preparation has since been performed; see below.
- The supplied course-guidance document emphasizes the syllabus, CVPR style,
  and project-paper structure. The syllabus and current assignment page were
  not supplied, so confirm current requirements with the course materials.
- No instructor feedback was present in the supplied files or the GitHub
  repository's issues/PRs. The proposal's no-target-performance-feedback
  guardrail is a planned protocol, not recorded instructor feedback.
- The GitHub repository was empty at preparation time. The local workspace
  previously resolved to the user's home-directory Git repository; an isolated
  repository has now been initialized here and connected to the specified
  remote. No commit or push was made.
- No `AGENTS.md` was found in the repository or its ancestor directories.

## Preparation and environment

- Local checkout: `main`, connected to
  `https://github.com/moDgass/plant-disease-background-augmentation.git`.
- Python: 3.14.3, Windows 11, 64-bit.
- CPU: AMD Ryzen 7 8840HS, 8 cores / 16 logical processors.
- RAM: 15.3 GiB. C: drive: 674.2 GiB free when inspected.
- GPU: AMD Radeon TM Graphics (Radeon 780M integrated); OpenCL 2.1 enumerates
  one AMD GPU. The original system Python had PyTorch 2.11.0+cpu, with neither
  CUDA nor HIP support, and no torchvision. OpenCL visibility does not make
  that PyTorch build GPU-capable. This project setup targets CPU PyTorch.
- A workspace `.venv` was created for the project with Python 3.14.3. The
  pinned requirements installed successfully: torch 2.15.0+cpu,
  torchvision 0.29.2+cpu, NumPy 2.4.3, Pillow 12.1.1, scikit-image 0.26.0,
  scikit-learn 1.8.0, pandas 2.3.3, matplotlib 3.10.8, and tqdm 4.67.3.
- `scripts/check_environment.py` passed: all project imports resolved and a
  randomly initialized MobileNetV3-Small completed one CPU forward pass with
  output shape `(1, 1000)`. `pip check` reported no broken requirements.
- Pinned selected image subsets are available locally under the ignored
  `data/raw/` directory. Model weights and source-only results now also exist
  locally; see the training status below.

## Dataset preparation (2026-11-26)

- Both proposed source commits were verified and selected image bytes were
  checked against their pinned Git blob IDs. Local candidate counts match the
  proposal: PlantVillage 1,000 / 1,909 / 2,127 / 1,771 and PlantDoc test
  9 / 10 / 9 / 11 for early blight / late blight / bacterial spot /
  Septoria respectively. All selected images decoded.
- Eight source byte duplicates and seven ambiguous or multi-image PlantDoc
  test candidates were excluded. All 421 selected PlantDoc train images were
  used only for the eligibility/overlap audit and are excluded from model use.
- Frozen usable counts (train / validation / holdout / external test):
  early blight 700 / 152 / 148 / 8; late blight 1,333 / 284 / 284 / 10;
  bacterial spot 1,487 / 320 / 320 / 5; Septoria 1,239 / 268 / 264 / 9.
- The [manifest](data/manifests/manifest.csv) SHA-256 is
  `231da03cd1a7bc8d93f6b0c179b1519c68b3401b4cbecb2396fa16b016f72db9`.
  [DATASET_AUDIT.md](DATASET_AUDIT.md) records mappings, terms, decisions,
  methods, checks, reproduction commands, and limitations.
- Source leaves absent from the upstream group metadata were conservatively
  pooled into training by class; 1,752 remain after duplicate exclusions.
  Validation and holdout therefore include only mapped leaves. Their
  representativeness and unknown links to mapped leaves remain limitations.
- The exact and perceptual screens found no source-to-PlantDoc test
  candidates; retained known groups and byte hashes do not cross splits.
  Screens cannot prove absence of all near duplicates or source overlap.

## Stages and dependencies

1. **Repository/environment preparation — complete** — isolated checkout,
   pinned direct dependencies, local environment installation, and import/device
   smoke check passed. The setup was verified before implementation work.
2. **Data provenance and eligibility audit — complete with limitations** —
   selected pinned sources, decoding, candidate screening and documented
   decisions are recorded in [DATASET_AUDIT.md](DATASET_AUDIT.md). Unknown
   provenance, third-party image rights and diagnoses remain unresolved.
3. **Freeze manifests and splits — complete with limitations** — frozen
   four-class grouped source split and external test subset are recorded and
   hashed. Unknown source groups are pooled into training; this does not prove
   independence from mapped leaves.
4. **Validate replacement masks and build pipelines — complete with
   limitations** — conservative source-only masks were screened and sampled;
   rare mask failures and retained background remain possible.
5. **Lock baselines and frequency experiment — complete** — A was trained and
   source-tuned; all nine paired CNN runs completed and their validation
   predictions were verified. Frequency is per eligible image per epoch.
6. **Locked evaluation and analysis — complete with limitations** — all ten
   models scored on the same frozen source holdout and PlantDoc cohort;
   paired bootstrap and matched error analysis are recorded below.
7. **Reproducibility and paper materials — complete, course confirmation
   pending** — the paper, source, bibliography, figures, local backup,
   predictions and tables are preserved. The team completes and submits
   course deliverables. Remote backup is not authorized and remains pending.

## Outstanding decisions and blockers

- Obtain the syllabus/current final-project instructions and any instructor
  feedback; neither is in the supplied material.
- Before redistribution, confirm the scope of PlantVillage's declared
  CC BY-SA 3.0 and PlantDoc's CC BY 4.0, including underlying third-party
  rights for internet-scraped images.
- The specified conditions are B, C50 and C100, with C50 versus B primary;
  probabilities apply independently per eligible image and epoch.
- Account for the mask screen's uneven class coverage, retained original
  background, uncertain rare failure rate, and the compute-limited four-epoch
  budget in interpretation.
- Treat unknown source-photo links, imperfect duplicate screening, and
  unverified diagnostic labels as limitations; use a new versioned manifest
  for any later eligibility changes, and label subsequent analyses exploratory.

## Historical model-pipeline smoke status (2026-11-26)

- Added source-only mask audit, color/LBP logistic regression, a shared CNN
  trainer for B/C50/C100, and separate stable-ID prediction exporters. The
  frozen manifest and its checksum were not changed.
- The four selected segmented source folders contain counterparts for all
  4,759 training images. The audit verified each segmented Git blob and source
  SHA-256. Geometry screening flagged 10 of 4,759; the other 4,749 require
  visual review and are **not automatically approved**. Four source-only
  audit grids per class are in `artifacts/mask_audit_verified_20261126/`;
  per-image hashes and statuses are in its `mask_inventory.csv`.
- Sampled originals and segmented images have matching dimensions and
  generally align spatially, but inspection found damaged pixels removed in
  at least one segmentation. Hole filling and four-pixel dilation do not
  prove margin or symptom preservation. Unreviewed and failed masks are
  ineligible; a single visually inspected mask was approved for a smoke test
  only, not for scientific runs. Further audit and a defensible acceptance
  procedure are required.
- Source-only smoke tests used 16 train and 16 validation images for the
  baseline and four train/four validation images for each CNN condition.
  B, C50 and C100 produced finite loss; model checkpoint reload and prediction
  export worked. A CPU two-epoch interrupted/resumed B smoke run exactly
  matched an uninterrupted run's model tensors and history. Evaluation
  preprocessing was deterministic for a real image, and synthetic
  compositing preserved all mask-selected original pixels. These are
  functional checks, not performance estimates.
- CNN source resizing is 224 x 224 with ImageNet normalization; no random
  crop. Replacement probability is per eligible image and epoch. One shared
  implementation isolates background randomness from ordinary augmentation
  and data order. The classifier initialization and pretrained weights are
  shared for matching seeds. The full training cohort, budget and seed
  schedule still require the planned source-only pilot and protocol lock.
- **Not yet verified:** lesion/margin preservation across approved images;
  reliable eligibility of the 4,749 unreviewed masks; a production mask
  review; CUDA behavior; and full-condition reproducible
  multi-seed runs. Do not score the frozen holdout or PlantDoc using smoke
  checkpoints.

## Historical source-only pilot and training status (2026-11-26)

- Baseline A used all 4,759 training and 1,024 validation images, seed 365.
  Validation macro-F1 was 0.6260633 / 0.6677745 / 0.6915833 / 0.6895139 for
  C = 0.01 / 0.1 / 1 / 10. C = 1 was selected; elapsed fitting, feature
  extraction, and reload check took 69.97 s. The independently reloaded
  checkpoint reproduced its macro-F1 on all 1,024 validation images. Output:
  `outputs/baseline_full_20261126/`.
- The measured full-source B pilot used seed 365, 4,759 training and 1,024
  validation images, 224-pixel inputs, batch 16, learning rate 0.0001, AdamW,
  cosine schedule and two CPU threads for one epoch. Source-validation
  macro-F1 was 0.9332980, training loss 0.4295405. It is a pilot, not a
  selected final comparison checkpoint. Epoch time including validation was
  139.92 s, or 34.0 training images/s amortized over validation; process
  elapsed time was 149.68 s. Sampled combined launcher/direct-child working
  set peaked at 788,140,032 bytes (about 752 MiB); this is a sampled sum,
  not an exact peak or unique memory. There were no stderr messages.
  The compact pilot record is `data/audit/pilot_provenance.json`. Original
  run files and measurement logs are preserved with per-file hashes in the
  external recovery archive recorded there.
- Naively scaling this B pilot to nine one-epoch runs suggests roughly
  21 minutes of epoch time, excluding startup and mask/compositing overhead.
  This is not a budget for converged training; longer runs and C-condition
  overhead have not been measured. Batch 16 and two threads are feasible
  pilot settings, not yet a locked final budget. The frozen holdout and
  PlantDoc have not been scored.
- The pilot's pretrained weight identifier is
  `MobileNet_V3_Small_Weights.IMAGENET1K_V1`; the local
  `mobilenet_v3_small-047dcff4.pth` SHA-256 was
  `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`.
  The baseline checkpoint SHA-256 is
  `16f4ecc3289dcf02d7df976227c523baa4bf2eaa731d8046521422f228aab8f5`;
  the B pilot best checkpoint SHA-256 is
  `26fe0949bb3baace575a3aa324464c82c07df0c9f7fb59df29b538158734bb13`.
  Both checkpoints were reloaded and their full validation scores reproduced.
- No Git commit exists. Each run records script hashes and has a local
  `code_snapshot/` whose scripts were checked against those recorded hashes.
  Snapshots were reconstructed from the intervening documented edits and
  hash-verified; they are archives, not separate runnable data roots. Later
  safety changes mean the current scripts differ from the B pilot snapshot.
  Strict resume rejects a changed script identity.
- The revised trainer reports replacement totals, rates, per-class counts,
  and epoch elapsed time. Full C runs now require a documented yes/no decision
  for every training image; a note is required for either decision. A complete
  CSV is necessary but does not itself establish that review was rigorous.
  An attempted full C100 preflight with the smoke review correctly failed
  before creating a run directory: 4,758 decisions missing. The smoke-only
  approval is not suitable for an experiment.
- Seven unit tests passed. A current C100 smoke run replaced exactly its one
  eligible image, reported 1/4 overall and 1/1 eligible, and exported source
  predictions. A two-epoch B interruption/resume test on current code matched
  uninterrupted model tensors and history excluding elapsed time. A current
  C50 smoke run completed with zero replacements for its single eligible image,
  as permitted by the random draw. Deterministic evaluation preprocessing was
  checked.
- At that time, mask review was the blocker. The subsequent sampled and
  automatically screened method and final runs are documented below.

## Mask QA plan (before new visual review)

Investigate the previously observed early-blight failure and test a conservative
convex-hull-based mask that keeps gaps between segmented leaf regions, with a
small added margin. Screen all training images for source/segmented integrity,
dimension and pixel alignment, and useful mask area. Before viewing new results,
select 20 eligible images per class by deterministic hash ranking (80 total),
plus the known failure and up to four unusually small/large masks per class.
Inspect original, segmentation, mask and composite; record missing diseased
tissue, missing margins and excessive retained background separately. Do not
count automatic passes as manual reviews. If systematic loss is observed,
revise the method and/or enlarge the sample before accepting it. Even a clean
sample cannot certify every mask. Eligibility must be frozen with mask hashes,
and rejected images remain in the common training cohort.

The v1 sample exposed an additional severe failure in area-extreme image
`7be8f21d16a41b14b3e2`: the upstream segmentation omitted much of a very dark
leaf, and even the convex hull missed its outer tissue. The known original
failure was visually repaired by the hull. Before inspecting v2, add a
conservative rejection of large dark connected regions immediately outside
the mask, then repeat the 20-per-class hash sample and area extremes and
inspect representative new rejections. This check can reject shadows and
cannot guarantee detection of all missing tissue.

The v2 rule rejected 401/700 early-blight images, substantially more than
the other classes. An independent deterministic 100-per-class diagnostic
sample estimated passes among v1-eligible images at 500 pixels as 44/75/75/74
and at 1,500 pixels as 73/88/93/95, respectively. A large shadow can trigger
this rule; the known failure's connected dark area is 2,353 pixels. For v3,
use 1,500 pixels, retaining the known-failure rejection, and select a fresh
20-per-class visual sample with seed `mask-qa-v3-365`. Inspect area extremes,
the known examples, and a separately selected set recovered from v2 before
deciding whether the relaxed threshold is defensible.

The v3 QA accepted masks for pilot use if the original leaf and visible
damaged regions were not visibly cut away in the composite, while allowing
background and shadows inside the conservative hull. The fresh sample
contained 80 hash-selected images (20/class), 16 area extremes (four/class),
and the original known-failure example, plus 20 independently hash-selected
cases recovered from the stricter v2 rejection (five/class). The original
known example's missing area is retained. The other known severe failure is
automatically rejected. No comparably large loss of visible diseased tissue
was identified in the displayed v3 sample; small edge loss cannot be ruled
out at contact-sheet resolution. The hull commonly retains substantial
original background and shadows. This visual sample is not a per-image
certification, and is small for estimating rare failures.

The resulting `artifacts/mask_hull_v3_20261126/inventory.csv` and actual mask
files are frozen for the pilot, SHA-256
`3cafe1f5eb3d234e2870ff607ab0f9fb4f018c208ad4241cbeb3a3bd557aac86`.
The inventory, summary, and sampled-case list are also preserved under
`data/audit/mask_v3_inventory.csv`, `mask_v3_summary.json`, and
`mask_v3_sample.csv`; the inventory binds each eligible PNG's hash.
Automatic eligible/total by class: early 497/700 (71.0%), late 1160/1333
(87.0%), bacterial 1339/1487 (90.0%), Septoria 1162/1239 (93.8%); overall
4158/4759 (87.4%). Rejections are 542 dark-region, 48 alignment, 10 excessive
mask area and one insufficient segmented foreground. Early blight has lower
coverage; dark shadows may produce false rejections, and rejection is not
random with respect to leaf appearance. C100 therefore does not replace
every training image, and C50's overall treatment rate is lower than 50%.
Among eligible images, mean replaced image area by class is about 43%, 57%,
42%, and 51%, respectively; replacement is partial because the hull also
retains background. Findings should be interpreted with these limitations.

| Class | Eligible | Rejected | Dark region | Alignment | Too large | Too little foreground |
|---|---:|---:|---:|---:|---:|---:|
| Early blight | 497 | 203 | 198 | 5 | 0 | 0 |
| Late blight | 1,160 | 173 | 155 | 9 | 9 | 0 |
| Bacterial spot | 1,339 | 148 | 116 | 31 | 1 | 0 |
| Septoria | 1,162 | 77 | 73 | 3 | 0 | 1 |
| Total | 4,158 | 601 | 542 | 48 | 10 | 1 |

After training, a reproducible inspection of three dark-region rejections per
class found many apparent shadow-triggered rejections and a serious missed-leaf
case (`2e9d611f45d7256d0dbe`, Septoria). This supports both the value and the
conservatism of the rejection rule; it does not estimate its sensitivity.
These examples were inspected after the protocol was locked and did not alter
eligibility or training.

## Locked source-only final protocol (before final runs)

The revised four-epoch paired pilot used all source data, seed 365, batch 16,
two CPU threads, learning rate 0.0001, AdamW and a four-epoch cosine schedule.
Validation macro-F1 by epoch was B: 0.93330, 0.96913, 0.96591, 0.97896;
C100: 0.85048, 0.93001, 0.93837, 0.94773. B took 783.54 s of epoch time;
C100 took 851.60 s, approximately 8.7% more in this sequential measurement.
The C100 validation score was still improving, so four epochs are a
compute-limited budget, not evidence of convergence. C100 replaced all 4,158
eligible images per epoch, 87.37% of the full cohort. No target data were used.

Lock the final matched protocol to four epochs, batch 16, learning rate
0.0001, two CPU threads, ImageNet V1 MobileNetV3-Small, AdamW and a cosine
schedule. Use paired model seeds 365, 366, 367 and corresponding separate
background seeds 1365, 1366, 1367 for B, C50 and C100. Each run uses all
4,759 training and 1,024 validation images, the same v3 inventory and
first-max source-validation macro-F1 checkpoint rule. Based on the pilots,
nine runs are expected to require about two CPU hours plus startup and
prediction verification; this is an estimate, not a result. The final
comparison cannot establish convergence beyond this budget.

## Completed matched training (2026-11-27)

All nine runs finished, with 4,759 common training images and 1,024 validation
images. The verification script reloaded every selected checkpoint via the
prediction entry point, exported validation predictions, checked IDs, labels
and probability consistency, and reproduced each checkpoint's source
macro-F1. All runs record the same manifest, mask-inventory and script hashes;
the repository has no Git HEAD, so the hash-verified code snapshot is in
`outputs/final_protocol_20261126/`. No holdout or PlantDoc predictions were
produced. Results and checkpoint SHA-256 values are in
`outputs/final_matched_20261126/verification.json`.

| Condition | Seed | Selected epoch | Validation macro-F1 | Epoch time sum (s) | Replacements across four epochs | Eligible rate | Full-cohort rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| B | 365 | 4 | 0.978956 | 841.8 | 0 | 0% | 0% |
| C50 | 365 | 4 | 0.961524 | 732.2 | 8,396 | 50.48% | 44.11% |
| C100 | 365 | 4 | 0.947727 | 705.1 | 16,632 | 100% | 87.37% |
| B | 366 | 4 | 0.974183 | 629.1 | 0 | 0% | 0% |
| C50 | 366 | 3 | 0.968486 | 670.0 | 8,198 | 49.29% | 43.07% |
| C100 | 366 | 4 | 0.948438 | 22,800.9* | 16,632 | 100% | 87.37% |
| B | 367 | 4 | 0.980093 | 648.8 | 0 | 0% | 0% |
| C50 | 367 | 4 | 0.968502 | 39,766.0* | 8,321 | 50.03% | 43.71% |
| C100 | 367 | 4 | 0.952380 | 767.8 | 16,632 | 100% | 87.37% |

*Wall-clock anomalies: C100/366 epoch 1 was 22,179.5 s, and C50/367 epoch 4
was 39,115.2 s, versus roughly 155–222 s for typical final epochs. The
cause was not determined; checkpoints and active CPU use were observed
afterward. These sums include those long intervals and should not be treated
as active compute times. All epochs completed and verification passed.

Run the locked protocol with a **fresh** output root using
`scripts/run_final.ps1 -OutputRoot <path> -MaskInventory <mask-directory>`;
add `-Resume` only for an interrupted run with identical code and settings.
The output includes each `best.pt`, `last.pt`, resolved configuration, history,
validation predictions, logs and final verification JSON. The local outputs
and raw/mask files are Git-ignored; preserve them separately as needed.

## Locked evaluation (2026-11-27)

Before evaluation, the nine checkpoint hashes and configurations were checked
against `verification.json`; a local checksum-indexed backup including the
selected checkpoints, histories, configurations, validation records,
baseline A, code snapshots, frozen manifest and mask metadata was created at
`backups/locked_models_20261127/`. It occupies 175,578,632 bytes including its
index (about 167.45 MiB). Each copied file was compared with its original.
The SHA-256 of `SHA256SUMS.txt` is
`45014b1583a94c2b4bafaf9d56e902bd8ad6a43c5e24c5a253d9d0bfc0d09d71`.
Raw images and mask PNGs are not included; their hashes and generation
metadata are included. The backup is local, on the same drive, and is not
protection against drive loss. No remote upload was made.

The same frozen holdout (1,016: 148 early, 284 late, 320 bacterial, 264
Septoria) and PlantDoc test cohort (32: 8 early, 10 late, 5 bacterial, 9
Septoria) were checked for IDs and labels. These 32 are the eligible subset
of 39 candidates. Predictions were saved before aggregate metrics were
calculated. `outputs/locked_evaluation_20261127/analysis_final/report.md`
contains every model's accuracy, macro-F1, class precision/recall/F1/support
and confusion matrix for validation, holdout and external test. Machine-
readable tables, per-image predictions, hashes and figures are alongside it.

External macro-F1 by seed 365/366/367: B 0.3976/0.5121/0.4145; C50
0.3736/0.5382/0.4782; C100 0.4859/0.4470/0.4431. Baseline A is 0.1712.
Source-holdout macro-F1 is 0.6882 for A, 0.9784–0.9802 for B,
0.9600–0.9640 for C50, and 0.9429–0.9534 for C100.

| External paired macro-F1 difference | Seed 365 | Seed 366 | Seed 367 | Mean | Seed SD | Paired test-resampling 95% CI for mean |
|---|---:|---:|---:|---:|---:|---|
| C50 - B (primary) | -0.0240 | +0.0261 | +0.0637 | +0.0220 | 0.0440 | [-0.0691, +0.1108] |
| C100 - B | +0.0883 | -0.0651 | +0.0286 | +0.0173 | 0.0773 | [-0.1188, +0.1454] |

The 10,000-draw percentile bootstrap resamples groups within each class,
using identical draws for all paired conditions and seeds. The mean's
interval is conditional on these three fitted seeds; the sample SD describes
seed variation separately. Holdout uses 254 known leaf groups. PlantDoc has
32 unknown-provenance singleton placeholders: treating these as independent
may underestimate uncertainty. Class-stratification fixes group counts by
class, prevents absent classes in these resamples and conditions on the
observed class composition; fixed four-class F1 uses zero for undefined
precision or recall. The external intervals include zero, so neither
replacement frequency demonstrates an external improvement.

Full-cohort replacement rates from saved histories are 0%, 43.07–44.11%,
and 87.37% for B, C50, and C100. The nominal 0/50/100% are probabilities
among eligible images, not coverage of all images or all background pixels.
Four epochs are a compute-limited budget; the interruption-inclusive timing
anomalies above remain unchanged and their cause is unknown.

The matched-error grid ranks up to four examples per treatment and outcome
by the number of paired seeds gaining or losing correctness, with a fixed
SHA-256 tiebreaker; all paired predictions are in `matched_errors.csv`.
For example, Septoria `7c5a50dbbd70d3ac1f04` improved in two seeds for both
C50 and C100, while early-blight `241b119f5b9b642852ea` was correct for B
and incorrect for each replacement model in all three seeds. The displayed
images have varied scene context; one bacterial-spot example includes both
a leaf and fruit. These descriptive examples do not identify a causal
mechanism, verify diagnoses, or justify changing eligibility after scoring.
Small class counts, uncertain source independence, imperfect masks and
background retained within the hull limit interpretation.

All analysis tables and both figures were regenerated twice from the saved
predictions and were byte-identical across ten output files. This is a locked
evaluation, not a basis for target-set tuning; any subsequent experimentation
must be labeled exploratory.

## Final course paper (2026-11-27)

The completed [paper PDF](paper/main.pdf), [LaTeX source](paper/main.tex),
[bibliography](paper/references.bib), generated tables and figure are in
`paper/`. It uses the official CVPR author-kit style at revision
`1fd57099832ec28725df5484471cb84e844403ff`, and contains four pages of
main text plus one separate references page, meeting the supplied guide's
4--8-page main-text requirement. The syllabus and current assignment page
were not supplied and should still be checked by the team; no instructor
feedback was found in the repository issues or pull requests.

The table/figure generator verifies the frozen manifest and mask inventory,
nine checkpoint hashes, prediction hashes and independently recomputed
accuracy and macro-F1, along with class counts and selected matched-error
counts. The final PDF was compiled with `pdflatex` and `bibtex` without
unresolved citations or overfull boxes, and all five rendered pages were
inspected. Build and regeneration commands are in [README.md](README.md).
The paper and project outputs have not been submitted or uploaded.

## Final presentation and submission package

Created the redesigned eight-slide PowerPoint at
`submission/final_presentation.pptx`, matching PDF at
`submission/final_presentation.pdf`, and embedded/standalone speaker notes.
Estimated speaking time is 8:20. The supplied course materials did not state
a final-talk duration; confirm any additional presentation requirements
before submitting. Exported and inspected all eight rendered slides for
clipping and readability. The deck now uses editable PowerPoint shapes for
the matched-condition diagram, source-versus-external plot and paired
interval plot. It includes distinct pinned images for all four folder-label
classes and a prediction-grounded error view. Dataset and mask examples are
actual pinned project images; the known segmentation failure, folder-label
limitation, split counts, replacement rates and uncertainty assumptions are
explicit. Generation is
reproducible with `submission/create_deliverables.py --output-dir <new-or-empty-directory>`;
export the matching presentation PDF with `scripts/export_presentation_pdf.ps1`.

The editable paper source is packaged at
`submission/plant_disease_paper_source.zip`. It contains the LaTeX source,
bibliography, generated tables, figure, CVPR style files, build instructions
and PDF reference copy. It is checked from a clean extraction without
datasets or ignored model outputs. The presentation was generated from the
frozen manifest and locked prediction analysis; exact external macro-F1
means are B 0.441394, C50 0.463359 and C100 0.458669. The primary paired
C50-minus-B mean is 0.021965, with interval [-0.069116, 0.110826].

The external bacterial-spot cohort has five images. Saved predictions show
B misses all five in each seed; the same image (ID
`bf71712fe56b0f5bed0a`) is correctly classified by C50 only in seed 366 and
by C100 in seeds 365 and 366. This is a descriptive observation, not a
stable class-specific benefit. See `submission/submission_checklist.md` for
completed deliverables and course requirements that remain unverified. No
training, target tuning, exclusion changes, evaluation overwrite, upload or
submission was performed.

## Full-project audit (data through deliverables)

Audited data/leakage controls, masking, training/checkpoints, evaluation
statistics, code quality, and the paper/presentation against the implemented
code and saved evidence, independently re-deriving results rather than
trusting prior documentation. All split counts (train 4,759, validation
1,024, holdout 1,016 with 254 known leaf groups, external test 32),
eligibility (4,158/4,759), observed replacement rates (C50 43.07-44.11%,
C100 87.37%), and headline macro-F1 figures (A holdout 0.6882/external
0.1712; mean external B/C50/C100 0.4414/0.4634/0.4587; primary C50-B
+0.0220 [-0.0691, +0.1108]; secondary C100-B +0.0173 [-0.1188, +0.1454])
were recomputed from raw manifests, checkpoints, and prediction CSVs and
matched exactly. `verify_final.py` and `analyze_locked_predictions.py`
reproduced byte-identical outputs when re-run against copies of the locked
artifacts. The 13-test unit suite passed, `check_environment.py` passed,
and the paper and presentation were rebuilt from their maintained
generators into isolated temporary locations (never overwriting locked
files) and found content-identical to the shipped deliverables. All eight
rendered presentation slides and all five paper pages were visually
inspected; no clipping, footers, mislabeled evidence, or numeric
inconsistencies were found.

One low-severity fix was applied: `PyYAML` was an unused direct dependency
(imported in `scripts/check_environment.py` only to print its own version;
no YAML files exist in the repository) and has been removed from
`requirements.txt` and the import/print in `check_environment.py`. This
does not affect any trained model, checkpoint, prediction, or locked
result; the test suite and environment check were re-run afterward and
still pass. `.gitignore` was also extended to cover `*.fls` and
`*.fdb_latexmk` LaTeX build byproducts (already excluded for `.aux`/`.log`/
etc.) produced when rebuilding the paper during this audit. No other
code, data, mask, training, evaluation, or deliverable issue was found; no
historical result was changed, retrained, or overwritten.

## Repository cleanup and reviewer package (2026-12-10)

Before removing obsolete output copies, created
`C:\Users\bazer\Downloads\C365-recovery-20261210.zip` outside the repository.
Its `MANIFEST.json` records each archived original path, byte length, and
SHA-256; all 82 archived files were read from the ZIP and their checksums
verified. The ZIP is on the same C: drive as this checkout: it guards against
an accidental cleanup mistake but not drive failure. The archive contains
the superseded pilot output folders, redundant analysis copies, original
documentation/generator files changed during cleanup, and LaTeX build
byproducts.

Removed pilot outputs and duplicate analysis directories from the active
`outputs/` tree only after this verification. Historical pilot measurements
remain summarized in `data/audit/pilot_provenance.json`; complete original
files and hashes remain in the archive. The canonical
`outputs/locked_evaluation_20261127/analysis_final/` and the
`outputs/final_protocol_20261126/scripts/` frozen provenance snapshot remain
intact. Final checkpoints, histories, predictions, masks, manifests,
exclusions, group records, and mask-review decisions remain local and
Git-ignored.

The maintained presentation generator now accepts `--output-dir` and was
run directly, without patching its source or redirecting its repository
root. `scripts/export_presentation_pdf.ps1` provides the documented Windows
PowerPoint PDF export. The reviewer ZIP is created outside the source tree;
it includes code, tests, compact provenance and manifests, source-validation
and locked test predictions, canonical analysis, final deliverables, and
required visual examples, but excludes raw datasets and large checkpoints.
It can reproduce analysis, lightweight checks, presentation generation and
PDF export (with Microsoft PowerPoint installed), and paper compilation.
Full retraining and checkpoint verification require the excluded raw
datasets and model checkpoints. See the current README for commands and
limits.

An isolated-package analysis run exposed that the analysis CLI did not resolve
relative `--predictions` and `--out` paths before recording input hashes. The
CLI now resolves both paths; the documented relative-path command was rerun
against the packaged predictions and regenerated all ten canonical analysis
files byte-for-byte. This path-handling fix does not alter locked inputs or
historical results.
