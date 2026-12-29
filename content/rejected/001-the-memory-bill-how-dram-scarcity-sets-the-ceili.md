---
dispatch: friction 001
tier: paid
status: draft
story_kind: new
generated: 2026-12-28
---
# The memory bill: why the price of DRAM, not model quality, now decides what you can run locally

Two markets set the ceiling on what AI can do on your own machine, and almost nobody reads them together.

The first is the contract market for DRAM — the general-purpose memory in every laptop and server — where suppliers are moving capacity toward AI accelerators and conventional prices are forecast to rise 58–63% in a single quarter [1].

The second is the systems literature on compressed inference, which has measured on a specific 16GB consumer laptop the point at which a smaller model stops being usable [2].

> Judgment: the first sets the price of the second. Memory is the one physical resource both the AI infrastructure buildout and local AI tooling draw from, so the allocation decision made in datacenter procurement is the same decision that determines what fits on the machine in front of you.

## A margin decision, not a supply accident

TrendForce's outlook, published 31 March 2026 and aimed at 2Q26, projected conventional DRAM contract prices up 58–63% quarter-over-quarter and NAND flash — the storage class inside SSDs and phones — up 70–75%, with DRAM suppliers reallocating capacity toward HBM and server applications [1]. HBM is high-bandwidth memory: the stacked RAM sold in packages bolted directly to AI accelerators.

The reason is stated in the source rather than inferred. Suppliers continue prioritizing server DRAM "due to its superior profitability," and are negotiating long-term agreements with key cloud service providers while North American providers accelerate AI inference deployments [1].

That is not a fab fire or an export control. It is memory makers reading a margin table and deciding where each wafer — the slice of silicon a fab cuts memory from — goes.

The consumer side is the funding source, not bystander. TrendForce identifies the gradual withdrawal of major suppliers from the consumer DRAM segment as the key driver of the market imbalance, and reports that price increases have pushed memory costs above selling prices for some products [1]. PC and smartphone vendors are "forced to reduce product capacities to curb demand for NAND Flash," eMMC/UFS — the embedded storage in phones and budget laptops — faces the tightest supply gap of any product segment, and meaningful NAND capacity expansion is unlikely until late 2027 or 2028 [1].

JPMorgan estimates that AI datacenter demand is creating a global memory capacity shortage with DRAM prices rising more than 400% [3].

> Judgment: the part that should change how you plan is that this is a reversible decision with an irreversible lag. A supplier can walk back out of consumer DRAM tomorrow. It cannot add NAND capacity before late 2027 at the earliest, so the configuration choices you make about memory this year are locked in for the life of the hardware you buy.

## The cliff is already measured

Berkeley EECS frames the field's central problem as "a growing bottleneck between memory-hungry LLMs and memory-constrained hardware platforms that limits adoption" [4].

The measurement behind that framing: a systematic evaluation of models from 0.5B to 14B parameters — the count of adjustable weights in the model — across seven post-training quantization methods, which store weights at fewer bits than the model was trained in, on a 16GB consumer laptop. It found a capability threshold at roughly 3.5 effective bits-per-weight, linear scaling of resource utilization with bits-per-weight, and a shift in the throughput bottleneck from communication overhead to computational latency as models shrink [2].

Bits-per-weight is the average number of bits used to store each parameter. "Effective" accounts for the layers that stay at higher precision even when the rest is compressed.

The cliff matters more than the slope. Above roughly 3.5 effective bits, cutting precision saves memory roughly linearly and costs quality slowly. Below it, quality falls faster than memory does. The memory budget does not only set how fast a local model runs — past that point it sets whether the model is usable at all.

> Judgment: the arithmetic is unforgiving, and it is mine rather than the paper's. A 14-billion-parameter model at 4 bits per weight is about 7GB of weights; at 8 bits it is about 14GB. On a 16GB laptop that also has to run an operating system and an application, the 8-bit version is not a configuration of the same product — it is a different machine. And the paper's threshold says you cannot simply keep compressing to buy your way back.

## The half of the memory bill that does not compress

The KV cache is the scratch space a model writes into as it reads your context; it grows with the length of the conversation and the size of the document you hand
