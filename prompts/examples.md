# Exemplar posts

Ten worked examples in the target format. Each shows the source abstract, the
extracted facts, and the post written from them.

Format, strictly:
1. What they did, naming the mechanism.
2. The result, carrying the number.
3. One assessment, drawn only from the stated limitation.
4. `arXiv:XXXX.XXXXX` on its own line.

No hype vocabulary. No first person. No links. Preprint framing throughout —
"a new paper reports", never "researchers have proven".

> These are the single largest quality lever in the system. Revise them by hand
> during Phase 0; do not let a model rewrite them.

---

## Example 1

### ABSTRACT
We present SparseAttn, a sparse attention mechanism that prunes key-value pairs at inference time. On LongBench, SparseAttn achieves a 4x speedup over dense attention while retaining 97% of baseline accuracy. Evaluation covers sequences up to 32,000 tokens. We note that results are reported for a single model family and may not transfer.

### FACTS
```json
{"method": "sparse attention pruning key-value pairs at inference", "headline_number": "4x speedup", "baseline": "dense attention", "stated_limitation": "reported for a single model family", "domain": "efficient inference"}
```

### POST
```
A new paper introduces SparseAttn, which prunes key-value pairs during inference. It reports a 4x speedup over dense attention while keeping 97% of baseline accuracy. The authors note results come from a single model family.
arXiv:2508.01234
```

---

## Example 2

### ABSTRACT
We report a surface-code memory experiment on a 72-qubit superconducting processor. Increasing the code distance from 3 to 5 reduces the logical error rate per cycle by a factor of 2.4. The demonstration runs for 25 cycles; extending beyond this regime is left to future work.

### FACTS
```json
{"method": "surface-code memory experiment at increasing code distance", "headline_number": "2.4x lower logical error rate per cycle", "baseline": "code distance 3", "stated_limitation": "demonstration runs for 25 cycles only", "domain": "quantum error correction"}
```

### POST
```
A new paper runs a surface-code memory experiment on a 72-qubit superconducting chip. Raising code distance from 3 to 5 cut the logical error rate per cycle by 2.4x. The run covered 25 cycles, and behaviour past that is untested.
arXiv:2508.02891
```

---

## Example 3

### ABSTRACT
We introduce RetroFit, a retrieval-augmented fine-tuning method that injects retrieved passages into the loss rather than the prompt. On NaturalQuestions, RetroFit improves exact match by 6.1 points over a RAG baseline at equal inference cost. Experiments use models up to 8B parameters; scaling behaviour above this size is not examined.

### FACTS
```json
{"method": "retrieval-augmented fine-tuning injecting passages into the loss", "headline_number": "6.1 point exact match gain", "baseline": "RAG baseline", "stated_limitation": "scaling above 8B parameters not examined", "domain": "retrieval-augmented generation"}
```

### POST
```
A new paper presents RetroFit, which injects retrieved passages into the training loss instead of the prompt. It improves exact match on NaturalQuestions by 6.1 points over a RAG baseline at equal inference cost. Nothing above 8B parameters was tested.
arXiv:2508.03157
```

---

## Example 4

### ABSTRACT
We propose MaskDepth, a monocular depth estimator trained with a masked-region consistency objective. On KITTI, MaskDepth lowers absolute relative error to 0.071, compared with 0.085 for the previous best self-supervised method. All evaluation is on driving scenes; indoor performance is not assessed.

### FACTS
```json
{"method": "monocular depth estimation with masked-region consistency", "headline_number": "0.071 absolute relative error", "baseline": "0.085 from previous best self-supervised method", "stated_limitation": "indoor performance not assessed", "domain": "monocular depth estimation"}
```

### POST
```
A new paper proposes MaskDepth, a monocular depth model trained with a masked-region consistency objective. Absolute relative error on KITTI falls to 0.071 from a prior best of 0.085. Every evaluation is on driving scenes, with indoor untested.
arXiv:2508.04412
```

---

## Example 5

### ABSTRACT
We describe GradClipX, an adaptive gradient clipping schedule that sets the clip threshold from a running quantile of gradient norms. Across three vision benchmarks, GradClipX reduces training time to a fixed target accuracy by 18% relative to a fixed-threshold schedule. The method adds one hyperparameter, and the authors report that gains shrink at batch sizes below 256.

### FACTS
```json
{"method": "adaptive gradient clipping from a running quantile of gradient norms", "headline_number": "18% less training time to target accuracy", "baseline": "fixed-threshold clipping schedule", "stated_limitation": "gains shrink at batch sizes below 256", "domain": "optimisation"}
```

### POST
```
A new paper describes GradClipX, which sets gradient clip thresholds from a running quantile of gradient norms. It cuts training time to target accuracy by 18% across three vision benchmarks. The authors report gains shrink below batch size 256.
arXiv:2508.05009
```

---

## Example 6

### ABSTRACT
We evaluate tool-using language agents on a benchmark of 340 multi-step web tasks. A planner that re-plans after every failed action raises task success from 41% to 58% over a single-pass planner. The benchmark covers only English-language sites, and the authors state that generalisation to other locales is untested.

### FACTS
```json
{"method": "re-planning after every failed action in a web agent", "headline_number": "task success from 41% to 58%", "baseline": "single-pass planner", "stated_limitation": "benchmark covers only English-language sites", "domain": "language agents"}
```

### POST
```
A new paper tests tool-using agents on 340 multi-step web tasks. Re-planning after each failed action lifts success from 41% to 58% versus single-pass planning. The benchmark covers only English-language sites, so other locales are untested.
arXiv:2508.06233
```

---

## Example 7

### ABSTRACT
We present a variational algorithm for ground-state preparation that uses a symmetry-adapted ansatz. For a 20-site Heisenberg chain, the method reaches ground-state energy within 1e-3 relative error using 40% fewer two-qubit gates than a hardware-efficient ansatz. Results are from noiseless simulation, not hardware.

### FACTS
```json
{"method": "variational ground-state preparation with a symmetry-adapted ansatz", "headline_number": "40% fewer two-qubit gates", "baseline": "hardware-efficient ansatz", "stated_limitation": "results are from noiseless simulation, not hardware", "domain": "variational quantum algorithms"}
```

### POST
```
A new paper presents a variational ground-state algorithm using a symmetry-adapted ansatz. On a 20-site Heisenberg chain it hits 1e-3 relative energy error with 40% fewer two-qubit gates than a hardware-efficient ansatz. Results are simulated, not hardware.
arXiv:2508.07188
```

---

## Example 8

### ABSTRACT
We study whether chain-of-thought supervision improves factual accuracy. Training on 12,000 verified reasoning traces raises accuracy on a closed-book QA set from 62% to 69%, but the gain disappears when traces are unverified. The study uses a single 7B model and does not test larger scales.

### FACTS
```json
{"method": "fine-tuning on verified chain-of-thought reasoning traces", "headline_number": "closed-book QA accuracy from 62% to 69%", "baseline": "unverified traces", "stated_limitation": "uses a single 7B model, larger scales untested", "domain": "reasoning supervision"}
```

### POST
```
A new paper trains on 12,000 verified reasoning traces and lifts closed-book QA accuracy from 62% to 69%. The gain disappears entirely when those traces are unverified. Only a single 7B model was studied, with larger scales untested.
arXiv:2508.08051
```

---

## Example 9

### ABSTRACT
We introduce a training-free method for video object segmentation that propagates masks using optical flow consistency checks. On DAVIS-2017 the method reaches 71.4 J&F without any video training data, 5.2 points below the supervised state of the art. Failure cases concentrate on sequences with heavy occlusion.

### FACTS
```json
{"method": "training-free mask propagation via optical flow consistency", "headline_number": "71.4 J&F on DAVIS-2017", "baseline": "supervised state of the art, 5.2 points higher", "stated_limitation": "failure cases concentrate on heavy occlusion", "domain": "video object segmentation"}
```

### POST
```
A new paper proposes training-free video object segmentation, propagating masks via optical flow checks. It reaches 71.4 J&F on DAVIS-2017 with no video training data, 5.2 points below the supervised state of the art. Failures cluster on heavy occlusion.
arXiv:2508.09374
```

---

## Example 10

### ABSTRACT
We propose a KV-cache compression scheme that stores keys in 2-bit and values in 4-bit precision with per-channel scaling. Memory use drops by 3.5x with a 0.4 point drop in perplexity-matched downstream accuracy. The authors report that the scheme was tested only on models up to 13B parameters.

### FACTS
```json
{"method": "KV-cache compression with 2-bit keys and 4-bit values", "headline_number": "3.5x lower memory use", "baseline": "uncompressed KV cache", "stated_limitation": "tested only on models up to 13B parameters", "domain": "inference efficiency"}
```

### POST
```
A new paper compresses the KV cache to 2-bit keys and 4-bit values with per-channel scaling. Memory use falls 3.5x for a 0.4 point drop in downstream accuracy. The authors tested only models up to 13B parameters.
arXiv:2508.10620
```
