---
dispatch: friction 017
tier: free
status: draft
story_kind: new
generated: 2027-01-01
---
# DeepSeek is benchmarking how well its models write kernels for Huawei's chips

DeepSeek's release note of 14 December for V4.1-Flash, tagged 1214, is titled "More Autonomy, Less Effort" [1]. The part worth your time is not a capability score. It is a section headed "Building towards recursive self-improvement," and inside it a benchmark for how well the model writes kernels for Huawei's Ascend accelerator [1].

A kernel is the small program that tells one specific chip how to execute a math operation — the layer where a model's arithmetic stops being portable and becomes a property of one vendor's hardware. Huawei's Ascend is the accelerator line China has been building to run large models with less NVIDIA silicon, and Notebookcheck reports this is the first time DeepSeek has trained on Ascend at all [2]. Tom's Hardware reports that V4.1-Flash was trained on Ascend 950DT chips alongside NVIDIA GPUs, and that the Ascend kernels the model now writes run about 3.57x faster than the kernels its predecessor wrote [3].

> Judgment: the 3.57x figure is a kernel-runtime number. It does not measure what it costs to move a training job off NVIDIA, and it should not be read as a switching-cost statistic. What it establishes is narrower and more useful: DeepSeek now has a scoreboard for kernel authorship on non-NVIDIA silicon, and it published the scoreboard.

> Judgment: kernel authorship is the seam where a model stops being a product and becomes an infrastructure project. Kernel quality decides whether a chip you can actually buy is economically usable, and it has been the part of the stack least amenable to automation. Scoring it gives a lab a direct optimization target, the same way a coding benchmark gives one to a coding model.

Recursive self-improvement is the hypothesis that a model can do the work of building and improving its successors. DeepSeek put that phrase in a heading of its own choosing rather than leaving it to commentators [1].

> Judgment: the mixed-silicon training run is background. The artifact is a lab measuring one narrow thing — how good its models are at writing kernels for hardware it does not make — and publishing the measuring stick in the same document. Watch the next release note for that benchmark with a higher number, and for whether the heading still says "building towards."

## Sources

1. https://api-docs.deepseek.com/news/news261214/
2. https://www.notebookcheck.net/DeepSeek-AI-trains-on-Huawei-Ascend-chips-for-the-first-time-as-China-cuts-its-Nvidia-reliance.1479776.0.html
3. https://www.tomshardware.com/tech-industry/artificial-intelligence/deepseek-trained-its-newest-v4-1-flash-on-huaweis-ascend-950dt-alongside-nvidia-gpus-in-its-own-tests-the-model-now-writes-ascend-kernels-that-run-about-3-57x-faster-than-its-predecessor
