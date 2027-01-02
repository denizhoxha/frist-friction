---
dispatch: friction 017
tier: paid
status: draft
story_kind: continue
generated: 2026-12-31
---
# The AI export line is written in gigabytes per second, not operations

The Export Controls Modernization Act of 2026 is enrolled — the final version passed by both chambers and sent to the president — and the line it draws around advanced AI hardware is not a compute figure. It is total DRAM bandwidth: 6,500 gigabytes per second. DRAM is the ordinary volatile memory that holds data while a chip is working; bandwidth, measured in gigabytes per second, is how fast data moves in and out of it. How many operations per second a chip can perform is a different quantity, and it is not the unit this control uses. [1]

## Where the number actually sits

The enrolled text does not restate the technical parameters in its own words. It defines the controlled configurations by pointing at an existing Commerce Department classification, ECCN 3A090. [1] An ECCN — an Export Control Classification Number — is the label in the Commerce Control List, the government's catalogue of controlled items, that decides whether a shipment needs a licence. So the 6,500 GB/s figure is a parameter of the catalogue entry the statute incorporates, not a number written into the bill. Congress legislated the machinery; the threshold sits one document over.

> Judgment: the unit is the story. A control written in operations-per-second regulates what a chip can do. A control written in gigabytes per second regulates how much memory a board is allowed to carry. Those are different engineering problems with different suppliers and different failure modes. And because the number lives in a Commerce catalogue rather than in the statute, the line is adjustable by an agency rather than fixed by Congress.

## What the statute adds

Three provisions do the work. No general licence may issue for the controlled configurations — a general licence is a standing authorisation that lets a whole class of shipments move without anyone filing anything, so withdrawing it turns every shipment of a covered board into its own application. The Bureau of Industry and Security, the Commerce bureau that issues export licences, must clear each licence with Congress at least fifteen days before issuing it. And coverage reaches entities whose ultimate parent is headquartered in a country of concern — the jurisdictions under the strictest US controls — not only entities physically located there. [1]

> Judgment: read together, these convert an administrative process into a legislative one. Throughput is bounded by the congressional calendar rather than by agency staffing, and the regulated object follows corporate structure rather than geography. Anyone modelling this as "the agency decides in N weeks" is modelling the wrong constraint.

## The other end of the same object

TrendForce, the market research firm that tracks memory pricing, forecasts high-bandwidth memory average selling prices to rise 121% in 2027. [2]

High-bandwidth memory, or HBM, is DRAM stacked vertically across multiple dies and placed right beside the processor so data travels a short distance at high rate; it is the memory used in training-class accelerator boards. [3]

TrendForce's earlier note in the same cycle put the mechanism plainly: tight DRAM supply gives suppliers greater pricing power. [4]

> Judgment: the statute and the forecast describe one physical object from opposite ends. The control counts aggregate memory bandwidth per board. The forecast prices the stacked memory that supplies it. When the memory market says supply is sold out, it is saying the regulated quantity is constrained — and because the regulated quantity is not compute, a story about chip supply does not capture it.

## The physical layer under the threshold

What sets how much bandwidth a board can carry? Stacking more DRAM dies, and stacking them fast enough. SK hynix's own technical documentation states that copper-copper hybrid bonding becomes necessary at sixteen layers and higher. [5]

Hybrid bonding joins two dies by pressing copper contacts directly together with no solder layer between them, at a pitch — the spacing between adjacent contacts — below one micrometre. [6]

The variant used for stacked memory is die-to-wafer bonding, in which individually tested dies are placed onto a wafer; the IEEE literature on this process treats its alignment and throughput problems as open manufacturing challenges rather than settled engineering. [7]

Applied Materials' packaging documentation frames hybrid bonding as a scaling requirement for the next generation of advanced packaging, not an option. [8]

> Judgment: this is where the threshold meets a manufacturing constraint, and the chain is shorter than it looks. Aggregate bandwidth tracks stack count times per-stack rate. Stack count is set by how many DRAM dies you can bond together well enough to sell. The sources establish those links, and they establish that die-to-wafer bonding still has open alignment and throughput problems. They do not give me a yield figure, so I cannot tell you how much headroom 6,500 GB/s leaves any particular vendor — that claim the evidence does not carry. The narrower one does: a threshold written in gigabytes per second is downstream a threshold on packaging capacity, which is a different bottleneck from compute.

## What the signature dispute does not change

Reuters reported on 24 December that the president would sign the bill imminently, citing an NBC News report. [9]

The Associated Press reported on 28–29 December that he would not sign it and that it would become law regardless. [10]

> Judgment: the two accounts disagree about who signs, not about what the text says. The dispute is about the mechanism of enactment, not the content of the control. Anyone waiting to see whether the bandwidth threshold survives should not be watching the signing ceremony.

## What to watch

> Judgment: three things are worth tracking, and none of them is the signature. First, whether Commerce amends ECCN 3A090 — the document the threshold actually lives in, and the only place the line has to change in order to move. Second, whether the fifteen-day congressional pre-clearance produces a visible backlog, which would tell you the control binds in practice rather than on paper. Third, HBM pricing: if the regulated quantity is memory bandwidth, the memory price curve is the control's shadow price, and a triple-digit forecast is a statement about how tight the regulated input is.

## The question to ask a supplier

> Judgment: the practical consequence for anyone specifying accelerator hardware is narrow and concrete. The question is no longer only how fast the board computes, but how much memory bandwidth it carries in aggregate — the number the control counts, and the number that a packaging constraint on someone else's production line now determines.

## Sources

1. https://www.congress.gov/119/bills/s6088/BILLS-119s6088enr.pdf
2. https://siliconanalysts.com/market/trendforce-hbm-asp-to-jump-121-in-2027-as-micron-sells-out-2026-12-22
3. https://blogs.sw.siemens.com/semiconductor-packaging/2026/04/24/hbm3e-hbm4-ic-design-guide/
4. https://www.trendforce.com/presscenter/news/20260602-13074.html
5. https://news.skhynix.com/en/tech-note-series-ep2/
6. https://newsletter.semianalysis.com/p/hybrid-bonding-process-flow-advanced
7. https://ieeexplore.ieee.org/document/10536945
8. https://www.appliedmaterials.com/content/dam/site/prod-tech/semi/doc/hybrid_bonding_scalev4.pdf.coredownload.inline.pdf
9. https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/
10. https://apnews.com/article/trump-china-chips-nvidia-controls-c71d4ef00d5decd2a4ab04734edd265d
