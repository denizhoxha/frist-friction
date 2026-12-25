---
dispatch: friction 004
tier: paid
status: draft
story_kind: new
generated: 2026-12-25
---
# Memory inflates, capability deflates — and only one of the two can be shipped

As of 23 November 2026, open-weight models — models whose trained parameters anyone can download — handled 78% of the tokens routed through OpenRouter, up from 31% a year earlier [12]. That is this week's news. The two price curves behind it are not: JPMorgan estimates DRAM — the ordinary memory chips inside every server — rose more than 400% in price between the start of 2024 and the end of 2026 on AI data-centre demand [1], while Epoch AI measures the price of reaching a fixed model-capability milestone falling between 9x and 900x per year [9].

Both curves are measured [1][10]. They are usually discussed by people who do not read each other. The connection is the story: the layer that is inflating is the layer the US government wrote export controls around, and the layer that is deflating is one no shipment control can reach.

## The inflating layer is already in the price statistics

In the second quarter of 2026, memory suppliers reallocated production capacity toward High Bandwidth Memory (HBM, DRAM stacked vertically and placed beside an AI accelerator so data can move fast enough to keep the chip busy) and toward server applications, while implementing what TrendForce calls catch-up pricing — suppliers raising prices toward the level AI-server buyers will bear, after years of underpricing [2]. By 30 September 2026 the same research firm reported that AI server demand was sustaining contract price increases across the year, with PC DRAM supply under pressure [3]. Hiper-global, which tracks spot and contract memory, recorded quarter-on-quarter increases in the double digits through the first half of 2026 [13].

This is not confined to data centres. JPMorgan documents pass-through into the consumer price index for software and accessories, the producer price index for storage devices, computer import prices, and a 0.2–0.4 percentage point lift in measured inflation [1]. IDC expects the shortage to reshape smartphone and PC markets through 2026, threatening both device pricing and specifications [4].

Why this matters if you buy hardware: the gigabytes that feed accelerators are the gigabytes in your laptop [4]. When a fab reallocates wafer capacity to HBM, the price lands on consumer devices. Memory contract price is no longer a stable background input to a 2027 budget.

## The control is drawn in memory terms, not compute terms

The standing permission today is License Exception HBM at 15 CFR 740.25, added to the export controls by interim final rule in December 2024 [8]: a carve-out letting certain HBM shipments proceed without an individual licence, on four conditions. The memory's bandwidth density — gigabytes per second of data movement per square millimetre of silicon — must be below 3.3. The buyer must be the designer of the co-packaged commodity, meaning the chip the memory will be packaged alongside. The goods may ship only to the packaging site, not to wherever the finished chip will live. And a discrepancy of more than 1% between units ordered and units shipped is a red flag [5]. The exception runs through 22 December 2026 [5].

Note what the threshold is. Not teraflops. Not transistor count. Gigabytes per second per square millimetre [5]. Whatever else that number is, Commerce chose to gate on a memory property — not on teraflops or transistor count. If you buy or build accelerators, that ratio is now a regulated quantity with a figure attached.

Note also where the exception is enforced: a packaging site, which is a physical building where dies get glued together [5]. Packaging capacity is countable in a way a licence is not.

## The boundary moved in January

The current standing policy dates from January. On 13 January 2026 Commerce announced a revised licence review policy for semiconductors exported to China [7]. The Federal Register notice published 15 January 2026 moved Nvidia's H200 and equivalent advanced computing commodities destined for China and Macau from a presumption of denial to case-by-case review, conditional on those products being commercially available in the United States and on exporter certifications about domestic supply [6].

The January rule governs the same regulated tier the HBM exception does — accelerators and the memory packaged beside them [6][5]. It widens who may license that hardware, and it does so on the inflating half of the stack. It does not touch a model file.

## The deflating layer cannot be shipped

Epoch's figures are prices per fixed capability milestone, not prices per token — the cost of hitting a stated level of performance, re-measured as cheaper models reach it [9]. Epoch's own 2026 follow-up carries the caveat that the "price of thought" is a more ambiguous construct than the price of other technologies, because a model that costs less per query may be doing less work or more [10]. A 2026 preprint integrating OpenRouter's 318 models, Epoch's 3,237 models and 62 milestone observations puts the token price decline at roughly 600-fold from 2020 to 2026 [11].

OpenRouter is a marketplace that routes API requests across many providers, so its traffic is a sample of production usage rather than the whole industry. On it, open-weight models handled 73% of routed tokens in the week of 9 November 2026 and 78% by 23 November, up from 31% in the week of 1 December 2025 [12].

Two figures keep that from being the whole story. From early January to late November 2026, paid tokens grew 52x while paid spend grew 8.4x, and average price per token fell 84%; closed-weight models still take nearly three-quarters of spend [12]. Volume has moved to open weights; revenue has not.

The composition shift is the sharper signal. API keys used by software agents rather than humans rose from 19% of OpenRouter tokens in December 2025 to 79% by November 2026, and the average agentic request carried 86,200 tokens against roughly 3,500 for human keys. Uncached input tokens now cost about 8x cached input, and output tokens about 28x cached output — cached meaning a stored intermediate result of a prompt reused instead of recomputed. What that premium prices is skipped recomputation, which is compute work; it is evidence that providers charge for avoiding work, not direct evidence about memory bandwidth [12].

## Where the two curves meet, and where I am inferring

Documented: memory prices are up more than 400% [1]. Capability prices are down by orders of magnitude [9]. The export control's gating variable is a memory property [5].

The link I am reading in, not reporting: long-context agentic work is memory-bandwidth-bound — its speed is limited by how fast data moves between memory and chip, not by how fast the chip computes. An agent running for tens of thousands of tokens has to hold a large body of intermediate state in fast memory between steps, and the cost of that is set by how fast memory can move data, not by how fast the chip adds numbers. This is not only my reading. A 2025 study of LLM inference working out where the bottlenecks actually are finds that once a long conversation's stored state (the KV cache) gets large enough, inference stops being limited by the chip's arithmetic and becomes limited by moving that state in and out of memory — and that typical workloads are past that line by a wide margin [14]. The regulator drew its control line at a bandwidth-density threshold [5]. The same physical property appears at both ends of the stack.

If that reading holds, the canonical chain has its last link backwards. The chain runs war → chip supply → compute prices → who can train frontier models. Training is a one-off capital event. Running is continuous, and its binding constraint is memory movement [14] — a cost input that is inflating — while the capability bought with that memory is deflating.

The magnitudes do not cancel [1][10], and it is worth being exact about why the inflating input still matters when deflation is larger. Capability deflation is per unit of intelligence; memory inflation is per unit of hardware. An actor can ride the deflating curve only by sourcing the inflating input — memory, or the accelerators it is packaged beside. Deflation lowers the price of thinking; it does not lower the price of the thing that has to hold the thoughts.

An actor inside the regulated tier pays the inflating price for hardware [1] and receives the deflating capability on top of it [10]. An actor outside the tier can still download the weights — a file that copies at zero marginal cost — and pays only for the memory it can source. Which suggests the geopolitics of AI adoption may be shaped less by which chips an actor can buy than by which tier it can afford to run — a reading, not a measured result.

## What this changes for you

If your cost model assumes token prices keep falling, it is right about list price [10] and incomplete about spend [12]. Tokens per request is the budget line, not price per token: a large multiplier on request size, applied to a price that fell 84%, still leaves spend up.

And every instrument in this piece operates on shipments — memory, accelerators, packaging sites [5][6]. None can reach a model file that is already published.

## Sources

1. https://www.jpmorgan.com/insights/global-research/artificial-intelligence/dram-memory-shortage-from-ai
2. https://www.trendforce.com/presscenter/news/20260331-12995.html
3. https://www.trendforce.com/presscenter/news/20260930-13258.html
4. https://www.idc.com/resource-center/blog/global-memory-shortage-crisis-market-analysis-and-the-potential-impact-on-the-smartphone-and-pc-markets-in-2026/
5. https://www.ecfr.gov/current/title-15/subtitle-B/chapter-VII/subchapter-C/part-740/section-740.25
6. https://www.federalregister.gov/documents/2026-01-15/2026-00789/revision-to-license-review-policy-for-advanced-computing-commodities
7. https://www.bis.gov/press-release/department-commerce-revises-license-review-policy-semiconductors-exported-china
8. https://public-inspection.federalregister.gov/2024-28270.pdf
9. https://epoch.ai/data-insights/llm-inference-price-trends
10. https://epoch.ai/publications/the-plunging-price-of-thought
11. https://arxiv.org/html/2603.28576v1
12. https://openrouter.ai/state-of-ai/2026
13. https://www.hiper-global.com/news/memory-and-ssd-update-mid-2026/
14. https://arxiv.org/abs/2601.19910

