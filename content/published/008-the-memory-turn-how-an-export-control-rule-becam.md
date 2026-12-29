---
dispatch: friction 008
tier: paid
status: draft
story_kind: new
generated: 2026-12-25
---
# The Memory Turn: a DRAM price forecast and an export-control rule, read together

J.P. Morgan Global Research estimates DRAM prices — the working memory inside servers, accelerators and phones — will rise more than 400% from the start of 2024 to the end of 2026 on AI datacenter demand [1]. That number circulates as a market story. It is also a policy story, and the policy half is the half that changes what you can build.

## A component became the constraint

Reuters documented an acute global memory shortage in December 2025 that forced AI firms and consumer-electronics makers to compete for the same dwindling supply [2]. Gartner put numbers on the pass-through: a 130% surge in combined DRAM and SSD prices by the end of 2026, lifting PC prices 17% and smartphone prices 13% against 2025, and reducing shipments in both categories [3].

The damage is not evenly spread. Counterpoint's teardown data shows the surge is disproportionately severe for entry-level smartphones and is shifting their bill-of-materials structure [4] — cheap devices lose memory, and therefore features, first, because a fixed retail price has to absorb a variable component cost.

Why the tightness persists is a supply-chain detail most readers skip. TrendForce forecast conventional DRAM contract prices — the negotiated bulk price, as distinct from spot — up 10–15% quarter on quarter in Q4 2026, with NAND (the memory in SSDs and phones) up 15–20%, citing constraints in component supply, packaging and testing capacity, and front-end DRAM production flexibility [5]. Packaging and testing is the step after wafers are cut; the front end is the wafer fab itself. The bottleneck is not only how many wafers exist but how many can be finished and how flexibly a fab can switch output between products.

Demand is running just as hot. IDC projects global semiconductor revenue passing $1 trillion in 2026, two years ahead of its prior expectation, driven by AI infrastructure [6].

## The rule that changed the question

On 16 November 2026 the Commerce Department's Bureau of Industry and Security issued an interim final rule — a regulation in force immediately, open to public comment — titled "Addressing Remote Access to Advanced Semiconductors." It was published 19 November 2026 at 91 FR 74970, and the comment period closes 19 January 2027 [7].

The scope is the part to read closely. It restricts exports to overseas data centers that remotely supply significant compute to Country Group D:5 — the Commerce country group that includes China — or to companies headquartered in Macau [8]. It requires data centers, foreign foundries and chip exporters to perform customer due diligence covering direct or indirect ownership or control, and carves out commercial recommender systems [9]. It adds license requirements for advanced semiconductors to Indonesia, Malaysia, Singapore, Thailand and Brazil on higher-than-normal diversion risk [9]. And it formally rescinds the regulations implementing the Biden-era AI Diffusion Rule, stating that rule was never enforced [9].

> Judgment: the title is the substance. The earlier framework was organized around chips moving and around who could obtain advanced AI capability; this rule is organized around remote access — whether a machine sitting in one jurisdiction can be used by an entity in another [8][9]. Weights are copyable. A datacenter seat is not.

## Where the two stories meet

TrendForce's 16 December 2026 bulletin reports that consumer DRAM demand has cooled markedly, that contract price gains are narrowing in early 2027 and could turn negative by year end [10].

In the same bulletin, TrendForce attributes the building of server memory inventory and the redirection of supply toward U.S. cloud providers to U.S. export controls limiting Chinese cloud providers' overseas computing capacity — and labels that attribution its own analysis [10].

> Judgment: that is the connection neither story carries on its own. A research house whose customers are memory buyers and server builders is stating in public [10] that an export-control rule changed where server DRAM physically goes [7]. The regime is now legible inside a commodity price series [10].

> Judgment, not sourced fact: the causal direction from rule to DRAM allocation is TrendForce's assertion [10] and has not been independently verified. The structural point holds either way — when a legal regime decides who may hold scarce compute [7], the component price stops being the thing that rations it [10].

## The other layer

Bain projects $5–6.5 trillion of datacenter buildout adding roughly 150 GW or more by 2030, with power, chips, labour and permitting constrained simultaneously [11]. In July 2026 AMD signed a deal with Core Scientific for up to 2.5 GW of datacenter capacity [12].

> Judgment: a chip company contracting gigawatts [12] is not behaving like a component supplier. It is behaving like a utility customer. When the vendor of the accelerator is also the buyer of the site, the unit at which compute gets allocated stops being a GPU model number and becomes a building with a power connection [11][12].

## What this changes for you

Memory is now a first-order input to serving cost — the cost of running a trained model to produce outputs — not a rounding error. If contract DRAM is rising 10–15% a quarter [5], inference pricing built on last year's hardware assumptions is stale.

Consumer-adjacent products get cut at the bottom of the range first [4]. Any plan that treats a cheap Android tier as a distribution channel needs re-checking against a 13% smartphone price increase [3].

If you rent, operate or resell capacity, the due-diligence obligation on direct or indirect ownership or control [9] is a procurement constraint before it is a legal one, and five additional destination countries now carry license requirements [9].

> Judgment: the open-weight question has been re-specified. The debate over whether to publish model weights — models whose parameters anyone can download and run — assumed the constraint was the file. The constraint is now the ability to legally obtain and operate the machines that run the file, and that constraint is being set at the component layer [5] and the facility layer [7] in the same quarter.

The rule is interim and the comment period is open until 19 January 2027 [7].

## Sources

1. https://www.jpmorgan.com/insights/global-research/artificial-intelligence/dram-memory-shortage-from-ai
2. https://www.reuters.com/world/china/ai-frenzy-is-driving-new-global-supply-chain-crisis-2025-12-03/
3. https://www.gartner.com/en/newsroom/press-releases/2026-02-26-gartner-says-surging-memory-costs-will-reduce-global-pc-and-smartphone-shipments-in-2026
4. https://www.counterpointresearch.com/en/insights/Memory-Price-Surge-Triggers-Shifts-in-Smartphone-BOM-Structure
5. https://www.trendforce.com/presscenter/news/20260930-13258.html
6. https://www.idc.com/resource-center/blog/semiconductor-market-to-surge-past-the-trillion-dollar-threshold-ai-infrastructure-drives-market-growth/
7. https://www.federalregister.gov/documents/2026/11/19/2026-23529/addressing-remote-access-to-advanced-semiconductors
8. https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529
9. https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf
10. https://www.trendforce.com/research/download/RP261216WI
11. https://www.bain.com/insights/ai-data-center-boom-can-we-build-it-if-they-come-technology-report-2026/
12. https://www.reuters.com/business/core-scientific-signs-ai-infrastructure-deal-with-amd-2026-07-28/
