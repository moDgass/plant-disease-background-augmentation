# Final presentation speaker notes

Estimated speaking time: 8:20, excluding audience questions. Scripts and separately labeled backup material are embedded in the PowerPoint notes.

## Speaker plan

| Slides | Speaker | Estimated time |
|---|---|---:|
| 1, 2, 8 | Mohamed | 2:25 |
| 3, 4 | Emmanuel | 2:30 |
| 5, 6, 7 | Michael | 3:25 |

## Spoken scripts

### Slide 1: Can Background Replacement Improve Tomato Disease Classification Across Datasets?

Mohamed — about 0:45.
Hello, we are Mohamed Gassama, Emmanuel Akanle, and Michael Bekele. Our question is whether replacing backgrounds during training helps a tomato disease classifier transfer from PlantVillage to Cropped PlantDoc. The left photograph is a PlantVillage source image; the right is a Cropped PlantDoc image with the same repository folder label. Notice how framing, lighting, and the surrounding scene differ. A classifier can learn both leaf symptoms and scene patterns, but this experiment tests a training change; it does not prove that background cues caused any particular error. These are early-blight folder-label examples, not independent diagnoses. Manifest IDs: source 4ec88195dfb425de58a4, external a3247587fb727793a064.

### Slide 2: Two datasets, four tomato folder-label classes

Mohamed — about 0:55.
PlantVillage and Cropped PlantDoc are separate image datasets. PlantVillage supplies the controlled source images; Cropped PlantDoc contributes more varied photographs for external testing. These four examples carry the four repository folder labels we used: early blight, late blight, bacterial spot, and Septoria leaf spot. They illustrate the variation in framing and surrounding context, not independently confirmed diagnoses. We retained 32 of 39 PlantDoc test candidates: eight early blight, ten late blight, five bacterial spot, and nine Septoria. Seven were excluded for ambiguous or conflicting labels or multi-image slides. Neither PlantDoc split was used for training or model selection. Images were selected by fixed manifest-hash ordering, not model success. Their manifest IDs are {'early_blight': '241b119f5b9b642852ea', 'late_blight': 'ae92ae55f59db42c352c', 'bacterial_spot': '3f4746ba5500d1142ef1', 'septoria_leaf_spot': 'd5ce62367d81f96ead9f'}. The repositories are PlantVillage revision 7f7ecc7 and PlantDoc revision 5467f60.

### Slide 3: Separate source splits; matched training conditions

Emmanuel — about 1:15.
The three PlantVillage boxes are splits from one source collection: training fits the model, validation selects its checkpoint, and a grouped holdout provides a separate source evaluation. Known leaf groups stay together in the holdout. PlantDoc is shown separately because it is a different dataset, not another PlantVillage split; none of its images is used to train or choose a model. MobileNetV3-Small is a compact convolutional neural network pretrained on ImageNet, then adapted with a new output layer for our four folder-label classes. B uses no replacement. C50 and C100 apply a fifty- or one-hundred-percent replacement probability to each eligible image. We matched the CNN settings across three paired seeds: 365, 366, and 367, with 224-pixel inputs, batch size 16, AdamW, four epochs, and checkpoint choice by source-validation macro-F1. A seed is a repeatable randomized run setting; pairing it lets us compare conditions under shared starting settings. The four-epoch budget is limited and does not establish convergence. Model A is a simpler reference using color and texture histograms with logistic regression.

### Slide 4: Masking needed a conservative fix to keep diseased tissue

Emmanuel — about 1:15.
Our first mask attempt relied too literally on an upstream segmented version. In this known audit example, that segmentation removes part of the diseased leaf. We switched to a conservative hull-based mask with a five-pixel margin and automatic alignment and dark-region checks, so more lesion-bearing pixels are kept. The tradeoff is that some original background or shadow can remain inside the mask. This is a real project audit example from PlantVillage early blight (manifest ID 68e8df20bebec3dade74), not a fabricated training output. The same eligibility screen accepted 4,158 of 4,759 training images (87.4%). Images with rejected masks remain in all three conditions and still receive ordinary augmentation; only replacement is skipped. The stated zero, fifty, and one-hundred percent rates are probabilities among eligible images. Actual full-cohort replacement was zero, 43.07–44.11% for C50, and 87.37% for C100. We used automatic checks across masks and a selected visual audit; sampled review cannot certify every image.

### Slide 5: Replacement trades source performance for uncertain transfer

Michael — about 1:10.
This chart follows the same three seeds across the conditions, with seed colors kept consistent: blue, amber, and teal. The dark diamonds show the mean. The left panel is the PlantVillage grouped source holdout, where replacement lowers the average from about 0.979 for B to 0.963 for C50 and 0.947 for C100; all six paired differences are negative. The right panel is the 32-image Cropped PlantDoc test. Its mean rises from about 0.441 to 0.463 for C50, then is 0.459 for C100, but the seed lines move in different directions. The vertical scales are intentionally different to show each panel clearly, so use the printed ranges rather than comparing line heights between panels. Macro-F1 means we calculate an F1 score separately for each disease and then average the four scores, giving each disease equal weight despite different sample counts. The x positions are nominal probabilities among eligible images, not full-cohort replacement fractions.

### Slide 6: C50 is positive on average, but the result is inconclusive

Michael — about 1:15.
The horizontal line for each treatment shows the paired 95 percent bootstrap interval; the dot is the mean difference from B. The dashed vertical line marks zero, meaning no average difference. C50 is our primary comparison: plus 0.0220 macro-F1, or plus 2.20 percentage points, with an interval from minus 6.91 to plus 11.08 points. The interval crosses zero, so the result remains inconclusive. C100 is secondary: plus 0.0173, about plus 1.73 points, with an interval from minus 11.88 to plus 14.54 points. The bootstrap resamples external examples in class-stratified groups and uses paired draws across models. It conditions on the three fitted seeds and the observed class composition; it does not include all training-seed variability. The PlantDoc image sources are unknown. If several images come from the same original photograph or source, treating singleton placeholders as independent could make uncertainty look too small.

The exact macro-F1 differences are +0.021965 for C50 and +0.017275 for C100. C50 seed differences are −0.02396, +0.02613, and +0.06372; C100 seed differences are +0.08829, −0.06508, and +0.02861. Seed-level sample SDs are 0.04399 for C50 and 0.07731 for C100. The interval conditions on these three fitted seeds and the observed class composition; it does not quantify all training variability.

### Slide 7: External errors: bacterial spot was hardest for baseline B

Michael — about 1:00.
This chart summarizes baseline B's correct predictions by the repository folder label. Its three seed runs make three predictions for each external image, so the denominators are three times the image support: 24 for early blight, 30 for late blight, 15 for bacterial spot, and 27 for Septoria. These repeated predictions help show how this fitted set of runs behaved, but they are not 96 independent photographs. The image is one retained PlantDoc example with the bacterial-spot folder label; B missed it in every seed. Across the class, B got zero of five bacterial-spot images correct in each seed. The image and chart describe errors, not a verified diagnosis or a proven background cause.

### Slide 8: Our answer

Mohamed — about 0:45.
Our answer is that background replacement reduced source performance consistently, while the external benefit remained uncertain. The average external scores increased slightly, but both intervals cross zero and the seed effects vary, so we do not claim a reliable transfer improvement. Imperfect masks, uneven class support, dataset differences, and limited training constrain our interpretation. A useful next experiment would collect more independent external photographs, improve and audit masks, and choose a longer training budget in advance. Those are design improvements to test next, not causes established by this study. Thank you.

## Backup evidence and Q&A (not spoken)

### Slide 7 notes

EVIDENCE (NOT SPOKEN) ---
Across all three B seeds, counts are early blight 15/24, late blight 24/30, bacterial spot 0/15, and Septoria leaf spot 13/27. The external image support is 8, 10, 5, and 9 respectively. The evaluated bacterial-spot example is manifest ID bf71712fe56b0f5bed0a. The results are descriptive and the small class supports limit interpretation.

### Slide 8 notes

Q&A (NOT SPOKEN) ---
Why not claim the C50 gain? The interval includes zero and the three seed differences have both signs.
Does the bootstrap include training-seed uncertainty? No. It conditions on the fitted three seeds; seed variation is reported separately.
Does this prove background shortcuts caused errors? No. We changed replacement frequency but did not measure which visual cues the model used.
Are the disease labels independently confirmed? No. They come from repository folders and may contain diagnostic noise.
Why is actual C50 below 50 percent? That probability applies only to eligible images, and each eligible image can be skipped by the per-image draw.

