# Dataset preparation and frozen cohort

Prepared 2026-11-26, without training or model-performance feedback. The
decision files and manifest are versioned audit artifacts, not proof of
clinical diagnoses or independent source photographs.

## Pinned sources and terms

| Dataset | Pinned source | Terms as stated upstream |
|---|---|---|
| PlantVillage | [spMohanty/PlantVillage-Dataset at 7f7ecc7](https://github.com/spMohanty/PlantVillage-Dataset/tree/7f7ecc7e1eaca78107e3affe7cb5abd9427e139a) | The pinned [Hugging Face dataset card](https://github.com/spMohanty/PlantVillage-Dataset/blob/7f7ecc7e1eaca78107e3affe7cb5abd9427e139a/README_HF.md) declares `cc-by-sa-3.0`. The pinned GitHub root has no separate license file; confirm the scope and obligations before redistribution. Cite Mohanty, Hughes, and Salathe (2016). |
| Cropped PlantDoc | [pratikkayal/PlantDoc-Dataset at 5467f60](https://github.com/pratikkayal/PlantDoc-Dataset/tree/5467f6012d78d1c446145d5f582da6096f852ae8) | Its pinned README and LICENSE state [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The README describes internet-scraped images; underlying third-party rights and provenance have not been independently verified. Cite Singh et al. (2020). |

These are source declarations, not legal advice. Raw images and model weights
are not committed. The source repositories themselves are not modified; local
copies are stored under `data/raw/`.

## Label mapping and candidate counts

Folder labels are not independently validated disease diagnoses.

| Canonical label | PlantVillage `raw/color` folder | PlantVillage candidates | PlantDoc `test` folder | PlantDoc candidates |
|---|---|---:|---|---:|
| `early_blight` | `Tomato___Early_blight` | 1,000 | `Tomato Early blight leaf` | 9 |
| `late_blight` | `Tomato___Late_blight` | 1,909 | `Tomato leaf late blight` | 10 |
| `bacterial_spot` | `Tomato___Bacterial_spot` | 2,127 | `Tomato leaf bacterial spot` | 9 |
| `septoria_leaf_spot` | `Tomato___Septoria_leaf_spot` | 1,771 | `Tomato Septoria leaf spot` | 11 |

All counts were checked against both the local selected files and the pinned
Git trees. SHA-1 Git blob IDs were checked against file bytes for every
inventoried image. The audit also read 421 images in the corresponding
PlantDoc train folders solely to detect overlap/label conflicts. They are all
excluded from the manifest's usable splits and must never be used for model
training, backgrounds, tuning, or checkpoint selection.

The selected PlantDoc Git tree contains Windows-invalid filenames in train
folders, so normal checkout fails on Windows. The extractor reads the pinned
Git blobs instead. Folder names are unchanged; filenames are percent-encoded
reversibly for the local filesystem, including literal `%`. The original Git
paths and local paths are both recorded, and
`data/raw/plantdoc_files/path_mapping.json` preserves the full mapping.

## Audit and review

- Pillow fully decoded all 6,807 source candidates, all 39 selected test
  candidates, and all 421 selected PlantDoc train audit files. No decode
  errors were observed. PlantVillage images are all 256 x 256 RGB; PlantDoc
  test dimensions range from 150 to 6,000 pixels wide and 150 to 4,000 high.
  Train audit images include one RGBA file.
- Each file has a SHA-256 hash. The near-duplicate screen compares 64-bit
  difference hashes (distance <= 4) **and** 63-bit DCT perceptual hashes
  (distance <= 6), plus exact byte equality, across all selected images except
  PlantDoc train-to-train pairs. This is a conservative candidate screen:
  crops, rotations, alternate views, and some resizes or similar leaves can
  escape it. A negative result is not proof of independence.
- All 13 surfaced pairs were visually reviewed using side-by-side thumbnails;
  decisions are in [duplicate_review.csv](data/audit/duplicate_review.csv).
  Eight pairs are byte-identical within PlantVillage late blight; one image per
  pair is excluded deterministically. One additional PlantVillage pair is
  grouped together. Two PlantDoc test/train pairs are byte-identical and two
  further pairs show the same photo. One identical image has conflicting
  bacterial-spot and Septoria folder labels; it is excluded from external test.
  The retained late-blight test image that also appears in PlantDoc train
  remains permissible only because **all** PlantDoc train files are excluded
  from every model-use split.
- Seven target test images are excluded in
  [target_exclusions.csv](data/audit/target_exclusions.csv): explicit
  mixed-disease/other-disease names, conflicting folder labels, or
  multi-image slides rather than individual photographs. These conservative
  decisions were based on file names and image content, not model results or
  a clinical diagnosis. Remaining folder labels may still be wrong.

## Grouping and frozen split

The pinned PlantVillage `leaf-map.json` identifies a leaf for 5,046 of 6,807
candidate images. One additional early-blight image is matched to leaf 2.0
using the pinned filtered leaf-map CSV's unique conflicted-copy filename.
For the remaining 1,760 candidates, the original leaf identity is unknown.
To prevent splitting unknown-related images against each other, all unknown
images of a class are placed in one conservative group assigned to training.
After the eight duplicate exclusions, 1,752 such images remain. This is a
protective pool, **not** a claim they are one leaf. Unknown images could still
relate to mapped leaves; the metadata does not establish otherwise. PlantDoc
group IDs are unknown singleton placeholders, not evidence of independence.

The split is class-wise and group-wise, seeded with `365`, with a target of
70/15/15 by retained image count. The unknown pools are forced to train;
remaining groups are shuffled deterministically and assigned to the largest
remaining count deficit. Because all unknown pools are in training, validation
and holdout cover only mapped leaves and may not represent the training
distribution. This is a material source-evaluation limitation.

| Canonical label | PV train | PV validation | PV holdout | PlantDoc external test |
|---|---:|---:|---:|---:|
| early blight | 700 | 152 | 148 | 8 |
| late blight | 1,333 | 284 | 284 | 10 |
| bacterial spot | 1,487 | 320 | 320 | 5 |
| Septoria leaf spot | 1,239 | 268 | 264 | 9 |
| **Total** | **4,759** | **1,024** | **1,016** | **32** |

The 7,267-row [manifest](data/manifests/manifest.csv) includes excluded
candidates and the audit-only PlantDoc train files, original and local paths,
versions, canonical labels, dimensions, hashes, source-group evidence,
conservative group IDs, splits, and reasons. Read only the explicit usable
`split` values. [manifest.sha256](data/manifests/manifest.sha256) records:

`231da03cd1a7bc8d93f6b0c179b1519c68b3401b4cbecb2396fa16b016f72db9`

Independent checks found zero known source-group or exact-byte-hash leaks
among retained splits, and zero screened candidate pairs between PlantVillage
and PlantDoc test. These checks do **not** rule out unscreened perceptual
matches, unknown shared leaves, unknown cross-dataset provenance, or
misdiagnoses. Target effective sample size may be smaller than 32.

## Reproduce / verify

After obtaining the pinned raw data as described below, from the project root:

```powershell
.\.venv\Scripts\python.exe scripts\extract_plantdoc.py
.\.venv\Scripts\python.exe scripts\audit_images.py
.\.venv\Scripts\python.exe scripts\freeze_manifest.py
Get-FileHash data\manifests\manifest.csv -Algorithm SHA256
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

The extraction verifies existing files and refuses changed content; the audit
and freeze commands refuse to overwrite differing existing outputs. On a
different machine, first obtain the exact pinned Git objects and selected
folders as described below, rather than running a normal PlantDoc checkout.
If source data or review decisions change, do not overwrite this frozen
manifest: make an explicitly versioned audit and manifest, with rationale.

For a **fresh** `data/raw/` directory, the following fetches the source subset
and the full PlantDoc Git object history. Do not run `git clone` over an
existing directory. The PlantDoc fetch can require substantial disk space.

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null
git clone --filter=blob:none --no-checkout https://github.com/spMohanty/PlantVillage-Dataset.git data\raw\plantvillage
git -C data\raw\plantvillage sparse-checkout init --no-cone
@(
  '/README.md', '/CITATION.cff', '/leaf-map.json',
  '/leaf_grouping/filtered_leafmaps/Tomato___Early_blight.csv',
  '/leaf_grouping/filtered_leafmaps/Tomato___Late_blight.csv',
  '/leaf_grouping/filtered_leafmaps/Tomato___Bacterial_spot.csv',
  '/leaf_grouping/filtered_leafmaps/Tomato___Septoria_leaf_spot.csv',
  '/raw/color/Tomato___Early_blight/',
  '/raw/color/Tomato___Late_blight/',
  '/raw/color/Tomato___Bacterial_spot/',
  '/raw/color/Tomato___Septoria_leaf_spot/'
) | Set-Content -Encoding ascii data\raw\plantvillage\.git\info\sparse-checkout
git -C data\raw\plantvillage checkout --detach 7f7ecc7e1eaca78107e3affe7cb5abd9427e139a
git clone --no-checkout https://github.com/pratikkayal/PlantDoc-Dataset.git data\raw\plantdoc
git -C data\raw\plantdoc cat-file -e '5467f6012d78d1c446145d5f582da6096f852ae8^{commit}'
git -C data\raw\plantdoc update-ref --no-deref HEAD 5467f6012d78d1c446145d5f582da6096f852ae8
.\.venv\Scripts\python.exe scripts\extract_plantdoc.py
```

Stop if any command fails. This reproduces the color-image dataset audit.
The four segmented PlantVillage folders were subsequently acquired locally
for the separate training-only mask pilot; add them to the sparse checkout
as described in [README.md](README.md) to reproduce that pilot.
