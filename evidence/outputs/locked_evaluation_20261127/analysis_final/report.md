# Locked evaluation

Four-class order: early_blight, late_blight, bacterial_spot, septoria_leaf_spot. Rows in confusion matrices are true labels; columns are predictions.
Source validation selected checkpoints; holdout and PlantDoc are separate evaluations.

## Model comparison

| Model | Split | n | Accuracy | Macro-F1 |
|---|---|---:|---:|---:|
| A | validation | 1024 | 0.7227 | 0.6916 |
| B_seed365 | validation | 1024 | 0.9834 | 0.9790 |
| C50_seed365 | validation | 1024 | 0.9688 | 0.9615 |
| C100_seed365 | validation | 1024 | 0.9570 | 0.9477 |
| B_seed366 | validation | 1024 | 0.9795 | 0.9742 |
| C50_seed366 | validation | 1024 | 0.9736 | 0.9685 |
| C100_seed366 | validation | 1024 | 0.9551 | 0.9484 |
| B_seed367 | validation | 1024 | 0.9844 | 0.9801 |
| C50_seed367 | validation | 1024 | 0.9746 | 0.9685 |
| C100_seed367 | validation | 1024 | 0.9609 | 0.9524 |
| A | holdout | 1016 | 0.7224 | 0.6882 |
| B_seed365 | holdout | 1016 | 0.9823 | 0.9784 |
| C50_seed365 | holdout | 1016 | 0.9685 | 0.9639 |
| C100_seed365 | holdout | 1016 | 0.9508 | 0.9429 |
| B_seed366 | holdout | 1016 | 0.9823 | 0.9790 |
| C50_seed366 | holdout | 1016 | 0.9665 | 0.9600 |
| C100_seed366 | holdout | 1016 | 0.9596 | 0.9534 |
| B_seed367 | holdout | 1016 | 0.9833 | 0.9802 |
| C50_seed367 | holdout | 1016 | 0.9705 | 0.9640 |
| C100_seed367 | holdout | 1016 | 0.9518 | 0.9444 |
| A | external_test | 32 | 0.2812 | 0.1712 |
| B_seed365 | external_test | 32 | 0.5000 | 0.3976 |
| C50_seed365 | external_test | 32 | 0.4688 | 0.3736 |
| C100_seed365 | external_test | 32 | 0.5625 | 0.4859 |
| B_seed366 | external_test | 32 | 0.6250 | 0.5121 |
| C50_seed366 | external_test | 32 | 0.5938 | 0.5382 |
| C100_seed366 | external_test | 32 | 0.5000 | 0.4470 |
| B_seed367 | external_test | 32 | 0.5000 | 0.4145 |
| C50_seed367 | external_test | 32 | 0.5938 | 0.4782 |
| C100_seed367 | external_test | 32 | 0.5625 | 0.4431 |

## Paired macro-F1 differences

The 95% percentile intervals use 10,000 paired, class-stratified group bootstrap draws (seed 3652026), with identical draws for all models and seeds. They reflect test-set resampling conditional on the three fitted models; seed sample SD is separate. Holdout uses known leaf groups; PlantDoc uses unknown-provenance singleton placeholders, so dependence can make its interval too narrow. Stratification fixes the original class composition in group counts and prevents missing classes; F1 uses four labels with zero division set to 0.

| Split | Comparison | Seed 365 | Seed 366 | Seed 367 | Mean | Seed SD | 95% CI for mean |
|---|---|---:|---:|---:|---:|---:|---|
| holdout | C50 - B | -0.0146 | -0.0190 | -0.0162 | -0.0166 | 0.0022 | [-0.0274, -0.0062] |
| holdout | C100 - B | -0.0355 | -0.0256 | -0.0357 | -0.0323 | 0.0058 | [-0.0488, -0.0166] |
| external_test | C50 - B | -0.0240 | +0.0261 | +0.0637 | +0.0220 | 0.0440 | [-0.0691, +0.1108] |
| external_test | C100 - B | +0.0883 | -0.0651 | +0.0286 | +0.0173 | 0.0773 | [-0.1188, +0.1454] |

## Observed treatment rates

Probabilities of 0%, 50%, and 100% apply per eligible training image per epoch. Rates below are computed from the four saved epoch histories and include the shared ineligible cohort.

| Model | Replacements | Eligible rate | Full cohort rate |
|---|---:|---:|---:|
| B_seed365 | 0 | 0.00% | 0.00% |
| C50_seed365 | 8396 | 50.48% | 44.11% |
| C100_seed365 | 16632 | 100.00% | 87.37% |
| B_seed366 | 0 | 0.00% | 0.00% |
| C50_seed366 | 8198 | 49.29% | 43.07% |
| C100_seed366 | 16632 | 100.00% | 87.37% |
| B_seed367 | 0 | 0.00% | 0.00% |
| C50_seed367 | 8321 | 50.03% | 43.71% |
| C100_seed367 | 16632 | 100.00% | 87.37% |

![Replacement frequency](replacement_frequency.png)

## Per-class metrics and confusion matrices

### validation

| Model | Class | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| A | early_blight | 0.4847 | 0.7303 | 0.5827 | 152 |
| A | late_blight | 0.6488 | 0.3838 | 0.4823 | 284 |
| A | bacterial_spot | 0.8827 | 0.9406 | 0.9107 | 320 |
| A | septoria_leaf_spot | 0.7657 | 0.8172 | 0.7906 | 268 |
| B_seed365 | early_blight | 0.9091 | 0.9868 | 0.9464 | 152 |
| B_seed365 | late_blight | 1.0000 | 0.9472 | 0.9729 | 284 |
| B_seed365 | bacterial_spot | 0.9969 | 1.0000 | 0.9984 | 320 |
| B_seed365 | septoria_leaf_spot | 0.9963 | 1.0000 | 0.9981 | 268 |
| C50_seed365 | early_blight | 0.9085 | 0.9145 | 0.9115 | 152 |
| C50_seed365 | late_blight | 0.9747 | 0.9507 | 0.9626 | 284 |
| C50_seed365 | bacterial_spot | 0.9816 | 1.0000 | 0.9907 | 320 |
| C50_seed365 | septoria_leaf_spot | 0.9813 | 0.9813 | 0.9813 | 268 |
| C100_seed365 | early_blight | 0.8926 | 0.8750 | 0.8837 | 152 |
| C100_seed365 | late_blight | 0.9779 | 0.9366 | 0.9568 | 284 |
| C100_seed365 | bacterial_spot | 0.9610 | 1.0000 | 0.9801 | 320 |
| C100_seed365 | septoria_leaf_spot | 0.9667 | 0.9739 | 0.9703 | 268 |
| B_seed366 | early_blight | 0.8830 | 0.9934 | 0.9350 | 152 |
| B_seed366 | late_blight | 0.9962 | 0.9296 | 0.9617 | 284 |
| B_seed366 | bacterial_spot | 1.0000 | 1.0000 | 1.0000 | 320 |
| B_seed366 | septoria_leaf_spot | 1.0000 | 1.0000 | 1.0000 | 268 |
| C50_seed366 | early_blight | 0.9400 | 0.9276 | 0.9338 | 152 |
| C50_seed366 | late_blight | 0.9786 | 0.9648 | 0.9716 | 284 |
| C50_seed366 | bacterial_spot | 0.9937 | 0.9875 | 0.9906 | 320 |
| C50_seed366 | septoria_leaf_spot | 0.9638 | 0.9925 | 0.9779 | 268 |
| C100_seed366 | early_blight | 0.8910 | 0.9145 | 0.9026 | 152 |
| C100_seed366 | late_blight | 0.9745 | 0.9437 | 0.9589 | 284 |
| C100_seed366 | bacterial_spot | 0.9550 | 0.9938 | 0.9740 | 320 |
| C100_seed366 | septoria_leaf_spot | 0.9731 | 0.9440 | 0.9583 | 268 |
| B_seed367 | early_blight | 0.9198 | 0.9803 | 0.9490 | 152 |
| B_seed367 | late_blight | 0.9891 | 0.9542 | 0.9713 | 284 |
| B_seed367 | bacterial_spot | 1.0000 | 1.0000 | 1.0000 | 320 |
| B_seed367 | septoria_leaf_spot | 1.0000 | 1.0000 | 1.0000 | 268 |
| C50_seed367 | early_blight | 0.9514 | 0.9013 | 0.9257 | 152 |
| C50_seed367 | late_blight | 0.9618 | 0.9754 | 0.9685 | 284 |
| C50_seed367 | bacterial_spot | 0.9845 | 0.9938 | 0.9891 | 320 |
| C50_seed367 | septoria_leaf_spot | 0.9888 | 0.9925 | 0.9907 | 268 |
| C100_seed367 | early_blight | 0.9000 | 0.8882 | 0.8940 | 152 |
| C100_seed367 | late_blight | 0.9746 | 0.9472 | 0.9607 | 284 |
| C100_seed367 | bacterial_spot | 0.9697 | 1.0000 | 0.9846 | 320 |
| C100_seed367 | septoria_leaf_spot | 0.9701 | 0.9701 | 0.9701 | 268 |

Confusion matrices (rows true, columns predicted, in the class order above):

- **A:** `111 27 6 8; 113 109 4 58; 0 18 301 1; 5 14 30 219`
- **B_seed365:** `150 0 1 1; 15 269 0 0; 0 0 320 0; 0 0 0 268`
- **C50_seed365:** `139 7 1 5; 14 270 0 0; 0 0 320 0; 0 0 5 263`
- **C100_seed365:** `133 6 6 7; 16 266 0 2; 0 0 320 0; 0 0 7 261`
- **B_seed366:** `151 1 0 0; 20 264 0 0; 0 0 320 0; 0 0 0 268`
- **C50_seed366:** `141 5 0 6; 9 274 0 1; 0 1 316 3; 0 0 2 266`
- **C100_seed366:** `139 5 2 6; 15 268 0 1; 1 1 318 0; 1 1 13 253`
- **B_seed367:** `149 3 0 0; 13 271 0 0; 0 0 320 0; 0 0 0 268`
- **C50_seed367:** `137 9 3 3; 7 277 0 0; 0 2 318 0; 0 0 2 266`
- **C100_seed367:** `135 7 3 7; 14 269 0 1; 0 0 320 0; 1 0 7 260`

### holdout

| Model | Class | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| A | early_blight | 0.4789 | 0.6892 | 0.5651 | 148 |
| A | late_blight | 0.6813 | 0.3838 | 0.4910 | 284 |
| A | bacterial_spot | 0.9003 | 0.9313 | 0.9155 | 320 |
| A | septoria_leaf_spot | 0.7212 | 0.8523 | 0.7812 | 264 |
| B_seed365 | early_blight | 0.9351 | 0.9730 | 0.9536 | 148 |
| B_seed365 | late_blight | 0.9890 | 0.9507 | 0.9695 | 284 |
| B_seed365 | bacterial_spot | 1.0000 | 1.0000 | 1.0000 | 320 |
| B_seed365 | septoria_leaf_spot | 0.9814 | 1.0000 | 0.9906 | 264 |
| C50_seed365 | early_blight | 0.9103 | 0.9595 | 0.9342 | 148 |
| C50_seed365 | late_blight | 0.9851 | 0.9331 | 0.9584 | 284 |
| C50_seed365 | bacterial_spot | 0.9845 | 0.9938 | 0.9891 | 320 |
| C50_seed365 | septoria_leaf_spot | 0.9664 | 0.9811 | 0.9737 | 264 |
| C100_seed365 | early_blight | 0.9034 | 0.8851 | 0.8942 | 148 |
| C100_seed365 | late_blight | 0.9851 | 0.9296 | 0.9565 | 284 |
| C100_seed365 | bacterial_spot | 0.9607 | 0.9938 | 0.9770 | 320 |
| C100_seed365 | septoria_leaf_spot | 0.9301 | 0.9583 | 0.9440 | 264 |
| B_seed366 | early_blight | 0.9412 | 0.9730 | 0.9568 | 148 |
| B_seed366 | late_blight | 0.9856 | 0.9613 | 0.9733 | 284 |
| B_seed366 | bacterial_spot | 0.9938 | 0.9969 | 0.9953 | 320 |
| B_seed366 | septoria_leaf_spot | 0.9887 | 0.9924 | 0.9905 | 264 |
| C50_seed366 | early_blight | 0.9496 | 0.8919 | 0.9199 | 148 |
| C50_seed366 | late_blight | 0.9611 | 0.9577 | 0.9594 | 284 |
| C50_seed366 | bacterial_spot | 0.9968 | 0.9875 | 0.9922 | 320 |
| C50_seed366 | septoria_leaf_spot | 0.9458 | 0.9924 | 0.9686 | 264 |
| C100_seed366 | early_blight | 0.9122 | 0.9122 | 0.9122 | 148 |
| C100_seed366 | late_blight | 0.9786 | 0.9648 | 0.9716 | 284 |
| C100_seed366 | bacterial_spot | 0.9691 | 0.9812 | 0.9752 | 320 |
| C100_seed366 | septoria_leaf_spot | 0.9545 | 0.9545 | 0.9545 | 264 |
| B_seed367 | early_blight | 0.9533 | 0.9662 | 0.9597 | 148 |
| B_seed367 | late_blight | 0.9821 | 0.9683 | 0.9752 | 284 |
| B_seed367 | bacterial_spot | 0.9907 | 1.0000 | 0.9953 | 320 |
| B_seed367 | septoria_leaf_spot | 0.9924 | 0.9886 | 0.9905 | 264 |
| C50_seed367 | early_blight | 0.9371 | 0.9054 | 0.9210 | 148 |
| C50_seed367 | late_blight | 0.9615 | 0.9683 | 0.9649 | 284 |
| C50_seed367 | bacterial_spot | 0.9845 | 0.9938 | 0.9891 | 320 |
| C50_seed367 | septoria_leaf_spot | 0.9811 | 0.9811 | 0.9811 | 264 |
| C100_seed367 | early_blight | 0.9097 | 0.8851 | 0.8973 | 148 |
| C100_seed367 | late_blight | 0.9710 | 0.9437 | 0.9571 | 284 |
| C100_seed367 | bacterial_spot | 0.9493 | 0.9938 | 0.9710 | 320 |
| C100_seed367 | septoria_leaf_spot | 0.9579 | 0.9470 | 0.9524 | 264 |

Confusion matrices (rows true, columns predicted, in the class order above):

- **A:** `102 21 6 19; 106 109 4 65; 2 17 298 3; 3 13 23 225`
- **B_seed365:** `144 3 0 1; 10 270 0 4; 0 0 320 0; 0 0 0 264`
- **C50_seed365:** `142 3 1 2; 13 265 0 6; 0 1 318 1; 1 0 4 259`
- **C100_seed365:** `131 3 4 10; 12 264 0 8; 1 0 318 1; 1 1 9 253`
- **B_seed366:** `144 2 1 1; 9 273 0 2; 0 1 319 0; 0 1 1 262`
- **C50_seed366:** `132 10 0 6; 6 272 0 6; 0 1 316 3; 1 0 1 262`
- **C100_seed366:** `135 4 1 8; 8 274 0 2; 3 1 314 2; 2 1 9 252`
- **B_seed367:** `143 3 2 0; 7 275 0 2; 0 0 320 0; 0 2 1 261`
- **C50_seed367:** `134 11 2 1; 7 275 0 2; 0 0 318 2; 2 0 3 259`
- **C100_seed367:** `131 8 4 5; 12 268 0 4; 0 0 318 2; 1 0 13 250`

### external_test

| Model | Class | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| A | early_blight | 0.3200 | 1.0000 | 0.4848 | 8 |
| A | late_blight | 0.0000 | 0.0000 | 0.0000 | 10 |
| A | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| A | septoria_leaf_spot | 1.0000 | 0.1111 | 0.2000 | 9 |
| B_seed365 | early_blight | 0.3750 | 0.3750 | 0.3750 | 8 |
| B_seed365 | late_blight | 0.4500 | 0.9000 | 0.6000 | 10 |
| B_seed365 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| B_seed365 | septoria_leaf_spot | 1.0000 | 0.4444 | 0.6154 | 9 |
| C50_seed365 | early_blight | 0.2222 | 0.2500 | 0.2353 | 8 |
| C50_seed365 | late_blight | 0.4706 | 0.8000 | 0.5926 | 10 |
| C50_seed365 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| C50_seed365 | septoria_leaf_spot | 0.8333 | 0.5556 | 0.6667 | 9 |
| C100_seed365 | early_blight | 0.4000 | 0.2500 | 0.3077 | 8 |
| C100_seed365 | late_blight | 0.5556 | 1.0000 | 0.7143 | 10 |
| C100_seed365 | bacterial_spot | 1.0000 | 0.2000 | 0.3333 | 5 |
| C100_seed365 | septoria_leaf_spot | 0.6250 | 0.5556 | 0.5882 | 9 |
| B_seed366 | early_blight | 0.5455 | 0.7500 | 0.6316 | 8 |
| B_seed366 | late_blight | 0.5714 | 0.8000 | 0.6667 | 10 |
| B_seed366 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| B_seed366 | septoria_leaf_spot | 0.8571 | 0.6667 | 0.7500 | 9 |
| C50_seed366 | early_blight | 0.3750 | 0.3750 | 0.3750 | 8 |
| C50_seed366 | late_blight | 0.5714 | 0.8000 | 0.6667 | 10 |
| C50_seed366 | bacterial_spot | 1.0000 | 0.2000 | 0.3333 | 5 |
| C50_seed366 | septoria_leaf_spot | 0.7778 | 0.7778 | 0.7778 | 9 |
| C100_seed366 | early_blight | 0.1429 | 0.1250 | 0.1333 | 8 |
| C100_seed366 | late_blight | 0.5000 | 0.8000 | 0.6154 | 10 |
| C100_seed366 | bacterial_spot | 1.0000 | 0.2000 | 0.3333 | 5 |
| C100_seed366 | septoria_leaf_spot | 0.7500 | 0.6667 | 0.7059 | 9 |
| B_seed367 | early_blight | 0.4000 | 0.7500 | 0.5217 | 8 |
| B_seed367 | late_blight | 0.5833 | 0.7000 | 0.6364 | 10 |
| B_seed367 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| B_seed367 | septoria_leaf_spot | 1.0000 | 0.3333 | 0.5000 | 9 |
| C50_seed367 | early_blight | 0.4545 | 0.6250 | 0.5263 | 8 |
| C50_seed367 | late_blight | 0.6000 | 0.9000 | 0.7200 | 10 |
| C50_seed367 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| C50_seed367 | septoria_leaf_spot | 0.8333 | 0.5556 | 0.6667 | 9 |
| C100_seed367 | early_blight | 0.4286 | 0.3750 | 0.4000 | 8 |
| C100_seed367 | late_blight | 0.5294 | 0.9000 | 0.6667 | 10 |
| C100_seed367 | bacterial_spot | 0.0000 | 0.0000 | 0.0000 | 5 |
| C100_seed367 | septoria_leaf_spot | 0.7500 | 0.6667 | 0.7059 | 9 |

Confusion matrices (rows true, columns predicted, in the class order above):

- **A:** `8 0 0 0; 8 0 2 0; 3 2 0 0; 6 2 0 1`
- **B_seed365:** `3 5 0 0; 1 9 0 0; 0 5 0 0; 4 1 0 4`
- **C50_seed365:** `2 6 0 0; 2 8 0 0; 1 3 0 1; 4 0 0 5`
- **C100_seed365:** `2 5 0 1; 0 10 0 0; 0 2 1 2; 3 1 0 5`
- **B_seed366:** `6 2 0 0; 2 8 0 0; 1 3 0 1; 2 1 0 6`
- **C50_seed366:** `3 4 0 1; 2 8 0 0; 1 2 1 1; 2 0 0 7`
- **C100_seed366:** `1 6 0 1; 2 8 0 0; 1 2 1 1; 3 0 0 6`
- **B_seed367:** `6 2 0 0; 2 7 1 0; 2 3 0 0; 5 0 1 3`
- **C50_seed367:** `5 3 0 0; 1 9 0 0; 1 3 0 1; 4 0 0 5`
- **C100_seed367:** `3 5 0 0; 1 9 0 0; 0 3 0 2; 3 0 0 6`

## Matched error inspection

Examples were ranked separately for each treatment and outcome by the number of paired seeds where that treatment changed correctness relative to B, descending, with SHA-256 of `matched-errors-365:<treatment>:<wins-or-losses>:<id>` breaking ties. Up to four per group are displayed; the same image can have wins and losses across seeds or appear in both treatments. The complete image-level paired predictions are in `matched_errors.csv`. These descriptive examples cannot establish why a prediction changed.

![Matched error examples](matched_error_examples.png)

The 32-image external cohort is small, class labels and photo independence are uncertain, and the conservative masks can retain background or miss some leaf pixels. The locked four-epoch budget is compute-limited. No causal mechanism or external benefit is established.
