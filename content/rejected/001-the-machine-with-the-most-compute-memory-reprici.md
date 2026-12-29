---
dispatch: friction 001
tier: paid
status: draft
story_kind: new
generated: 2026-12-27
---
# The machine with the most compute: memory repricing, 816B parameters on four Macs, and a phone that approves shell commands

> Judgment: The binding constraint on the AI buildout has moved from accelerators to memory, and the allocation of memory is now settled by negotiated contracts between suppliers and the buyers who can pay. That is why the first-party engineering response this quarter is to need fewer bytes rather than to buy more of them.

## The exit that was never about consumer demand

On 3 December 2025 Micron announced it was leaving the Crucial consumer business — the retail line of RAM and SSDs sold to individuals — "to improve supply and support for our larger, strategic customers in faster-growing segments" [1].

Crucial-branded products stop shipping at the end of February 2026, with existing warranties honoured [2].

The driver is price sensitivity rather than weak demand: memory makers are serving server and AI customers because those buyers absorb increases, and Micron scaled back consumer PC memory in December to preserve supply for AI chips and data centres [3].

Two terms do the rest of the work. DRAM is the working memory in a laptop or server — the pool a model's weights must physically fit into. HBM (high-bandwidth memory) is the stacked, faster variant soldered beside AI accelerators, and it competes for the same silicon.

## The price is cooling for the wrong reason

TrendForce, via Tom's Hardware, projects conventional DRAM contract prices up 13–18% quarter on quarter in Q3 2026 and NAND flash — the memory inside an SSD — up 10–15%, a sharp deceleration from roughly 60% jumps in Q2 and driven by consumer OEMs' inability to absorb costs rather than by any improvement in supply [4].

TrendForce's own note states that suppliers will push substantial contract increases and will balance HBM and conventional DRAM allocation according to negotiated pricing [5].

A second TrendForce note states that suppliers are directing capacity toward AI-related applications and that DRAM contract prices continue rising amid shortages and demand [6].

The structural reason is arithmetic: HBM consumes roughly three times the wafer cost per bit — three times the silicon area for the same number of bits — which keeps AI memory prices elevated through 2027 [7]. Reported DRAM price increases of 80–90% across 2026 follow from that redirection of capacity [8].

> Judgment: an affordability ceiling is not a supply fix. When the brake on price is what buyers can pay rather than what fabs can make, allocation is decided at the negotiating table, and buyers who do not negotiate are price-takers. Micron's exit is that settlement made explicit in a press release.

## The same memory decides how much model you can run

Apple's machine-learning research group published a distributed-inference write-up on 15 October 2026 describing Muse Spark Open: 816 billion total parameters, 42 billion active per token, a mixture-of-experts architecture — a model that wakes only a slice of its weights for each token — evaluated in NVFP4, a 4-bit number format, generating over 36 tokens per second on a cluster of four Mac Studios at 8,192-token context, the amount of text the model can hold in view at once [9].

Thirty-six tokens per second is fast enough for interactive use, and the scaling path is stated as starting on a single Mac Studio with up to 512GB of unified memory — one pool shared by CPU and GPU, so weights are not copied across a bus — then scaling out across multiple Macs using an RDMA over Thunderbolt driver, which lets one machine read another's memory directly over the Thunderbolt cable; Apple says a popular use of local models on Mac Studio is running agentic experiences in a private environment, including agentic coding applications that need large contexts [9].

The framework underneath is MLX, an array-computing library optimised for Apple silicon's unified memory architecture [10].

> Judgment: read those engineering choices as a response to memory pricing, not to chip supply. Quantise to 4 bits, sparsify with experts, shard across four consumer desktops over a cable that ships with the machine — each choice buys capacity per dollar. A lab that expected cheap memory would have written a different post.

## The third option

LM Studio shipped Bionic for iOS on 22 December 2026, and its documentation states the architecture plainly: load large local models on the machine with the most compute and query them from your phone or iPad, with the host being a Mac, a PC, a dev box, or a cloud VM [11].

The agents on the host are not chat-only. They read files, run shell commands and edit code, with tool-call approval — the app asking a human before executing — and diff inspection performed from the phone via a notification; the traffic runs end-to-end encrypted over LM Link, built with Tailscale, a service that creates a private network between your devices, which LM Studio positions as avoiding opened ports and avoiding uploading your workspace to a third-party server [11].

Independent coverage of the same launch confirms the date and its reliance on existing LM Link technology to reach agents running on Macs or PCs [12].

> Judgment: this is the answer to the question the memory squeeze forces. If you cannot buy the memory, you do not have to own the compute either — you need a box that already has it, a tunnel to it, and a surface where a human approves what it does.

## The layer that absorbs the difference

Apple's developer documentation warns that the on-device foundation model changes with iOS, iPadOS, macOS and visionOS 26.4 updates, and that developers must re-test their prompts to verify app behaviour [13].

> Judgment: that warning is the tax, and it is the part nobody prices. A model coupled to an operating-system version is not a stable dependency; every OS update is a re-validation event for anything whose behaviour depends on model output. The same tax applies to anyone running weights on a machine they own — quantisations, runtimes and drivers all move — and it is paid in engineering hours rather than in dollars.

> Judgment, not sourced fact: the memory squeeze and the migration of frontier-class inference into owned boxes are the same market event. Memory repriced by negotiation pushed the interesting work onto architectures that need fewer bytes per token and onto topologies that pool memory across machines. What is left over for practitioners is access control and maintenance: a shell on a machine you reach by tapping a notification, and an OS update that can change what the model does underneath you.

> Judgment: three decisions follow. Procure memory only when you must, and treat any quoted price as a negotiated number you may not get. If you want frontier-class inference on hardware you control, the plan is quantisation plus sharding plus a machine that already has the memory — not a purchase order. And whatever you run, budget for the approval path and the update churn, because that is now the scarce resource.

## Sources

1. https://investors.micron.com/news/press-release/2025/Micron-Announces-Exit-from-Crucial-Consumer-Business-12-03-2025/default.aspx
2. https://www.wsj.com/tech/micron-to-wind-down-crucial-brand-to-focus-on-ai-data-center-market-cd619d9e
3. https://www.business-standard.com/technology/tech-news/ai-memory-shortage-hbm-ram-prices-surge-nvidia-micron-samsung-126011100109_1.html
4. https://www.tomshardware.com/pc-components/ram/memory-price-surge-begins-to-cool-as-consumers-hit-affordability-limit-ai-demand-still-keeps-dram-and-nand-prices-climbing-through-q3-2026
5. https://www.trendforce.com/research/download/RP260527UC
6. https://www.trendforce.com/research/download/RP260206EZ
7. https://via.news/technology-ai/hbm-s-3x-wafer-cost-keeps-global-ai-memory-prices-elevated-through-2027
8. https://electroniccomponent.com/dram-price-surge-2026-ai-memory-chip-market/
9. https://machinelearning.apple.com/research/mlx-distributed-inference
10. https://opensource.apple.com/projects/mlx/
11. https://lmstudio.ai/blog/bionic-ios
12. https://9to5mac.com/2026/12/22/lm-studio-brings-its-agentic-ai-app-bionic-to-the-iphone-and-ipad/
13. https://developer.apple.com/documentation/Updates/FoundationModels
