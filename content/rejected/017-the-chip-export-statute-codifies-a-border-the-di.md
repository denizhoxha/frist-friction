---
dispatch: friction 017
tier: paid
status: draft
story_kind: new
generated: 2026-12-31
---
# The switching cost is the control

An export control that works by making chips hard to obtain is worth exactly as much as moving to a different chip ecosystem costs. That cost is engineering, not statute: the kernels — the low-level programs that tell one specific chip how to perform a computation — are written for one vendor's hardware and do not run on another's. On 14 December a Chinese lab published a model trained on both ecosystems at once and reported that the model now writes kernels for the rival hardware. The thing being controlled is paying down the cost of leaving it.

## The run

Bloomberg reported on 14 December that DeepSeek, a Chinese AI lab, released an upgrade to its model trained on Nvidia and Huawei chips together [9].

Tom's Hardware reports the model, V4.1 Flash, was trained on Huawei's Ascend 950DT — the Chinese alternative to Nvidia's data-center GPUs — alongside Nvidia GPUs, and that in DeepSeek's own tests it now writes Ascend kernels that run about 3.57x faster than its predecessor's [10].

> Judgment: this is the item that matters, and it is being read as a product story. A training job that spans two ecosystems treats compute — the processing capacity used to train and run models — as a pool rather than as a set of national objects. A model that writes kernels for the rival ecosystem automates the porting cost, the engineering work that used to make switching chips expensive.

> Judgment, not sourced fact: the 3.57x figure is the lab's own measurement, not an independent benchmark, and it measures kernel speed rather than the cost of migrating a training job. Read it as direction, not number. The direction is what undercuts a control: if the work of moving between ecosystems is being automated, the deterrent value of making one ecosystem hard to obtain falls with it.

## The border

On 2 December Nvidia CEO Jensen Huang told lawmakers that Nvidia chips had reached China [5].

TechCrunch's summary of the hearing was a single word: "Yikes" [6].

The question the Council on Foreign Relations posed after the testimony is the one the hearing left open — whether Washington can stop AI chip smuggling at all, meaning routing chips through intermediaries in third countries to reach a barred destination, which defeats a border rule by never presenting the object at the border [7].

> Judgment: Huang's statement is not a scandal detail, it is a specification failure. The law's unit of enforcement — an identifiable shipment at an identifiable point — is the thing being routed around. A statute that regulates crossing is structurally weak against a practice defined by not crossing.

## The channel

On 10 December, at a House Intelligence hearing, Nvidia said it will overhaul chip sales outside the United States [8].

> Judgment: read that as infrastructure, not public relations. When a vendor restructures its own sales channel, the traceability a government cannot supply at the border gets rebuilt inside the company — customer screening, destination controls, contractual limits on resale. For anyone buying accelerators (the chips used to train and run AI models) outside the United States, the approval path changes before any new statute takes effect.

## The mirror

China's rare-earth export controls — rare earths being the mineral group used in magnets and much high-tech manufacturing — assert extraterritorial jurisdiction, the reach of one country's law over conduct outside its own borders, and include a 50% rule, a content threshold that decides whether an item falls inside the controls regardless of where it was made [11].

A related rule keyed to a 0.1% content threshold has been paused until 10 January 2027 [12].

> Judgment: a percentage threshold and an extraterritorial reach are both tools for governing flows rather than places. Beijing is doing to materials what Washington is doing to chips: writing rules that follow an object past the border. Neither government has solved the enforcement problem the other created.

## What connects

> Judgment: the four December events are one argument. The statute assumes silicon has a nationality that survives a border. The testimony says the chips arrived anyway. The sales overhaul says the vendor is building its own traceability because the border's is not sufficient. The training run says the two ecosystems are substitutable inside a single job, with the switching cost being paid down by the model. The rare-earth rules say the other side reached the same conclusion and is legislating around the border rather than through it.

The legal frame is dated and public: the Senate passed export-control legislation on 20 December amid concerns about Nvidia [1], and the House passed its own measure to tighten AI export controls [2]. For a buyer the operative documents are the enrolled text of S. 6088 [3] and the Congressional Research Service report on U.S. export controls and Chinese advanced semiconductors, posted 2 December [4].

> Judgment, not sourced fact: the layer that will actually allocate AI compute over the next year is not the statute. It is vendor sales policy, diversion practice, and compiler portability — three layers no export bill governs directly. The statute matters because it sets the legal exposure those three layers have to route around.

> Judgment, not sourced fact: for anyone procuring accelerators, the question in January is not what the statute permits but whether your vendor's new sales channel will clear your destination, and whether your training stack can run on a second ecosystem at all. The first is a paperwork question. The second is the one that just got cheaper to answer.

Everything else in December is directional; the one hard date in the sequence is 10 January 2027, when the paused rare-earth rule resumes [12].

## Sources

1. https://www.reuters.com/legal/government/us-senate-passes-export-control-legislation-amid-nvidia-concerns-2026-12-20/
2. https://apnews.com/article/chips-china-nvidia-export-controls-c9e2cf6aa5d50855eb8328f43faa74f7
3. https://www.congress.gov/119/bills/s6088/BILLS-119s6088enr.pdf
4. https://www.everycrsreport.com/files/2026-12-02_R48642_4669e0b3dfc3d3e41628409ea90b59e7fd8138e3.html
5. https://www.cnbc.com/2026/12/02/jensen-huang-nvidia-chips-china-testimony.html
6. https://techcrunch.com/2026/12/02/nvidia-ceo-jensen-huangs-hearing-in-a-word-yikes/
7. https://www.cfr.org/articles/after-jensen-huangs-testimony-can-washington-stop-ai-chip-smuggling
8. https://www.npr.org/2026-12-10/nx-s1-6070743/nvidia-jensen-huang-house-intelligence-hearing
9. https://www.bloomberg.com/news/articles/2026-12-14/deepseek-releases-ai-upgrade-trained-on-nvidia-huawei-chips
10. https://www.tomshardware.com/tech-industry/artificial-intelligence/deepseek-trained-its-newest-v4-1-flash-on-huaweis-ascend-950dt-alongside-nvidia-gpus-in-its-own-tests-the-model-now-writes-ascend-kernels-that-run-about-3-57x-faster-than-its-predecessor
11. https://www.whitecase.com/insight-alert/china-imposes-extraterritorial-jurisdiction-and-50-rule-export-controls-rare-earth
12. https://www.materialsdispatch.com/en/blog/china-0-1-percent-rare-earth-rule-mofcom-2026
