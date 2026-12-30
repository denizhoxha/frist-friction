---
dispatch: friction 010
tier: paid
status: draft
story_kind: continue
generated: 2026-12-29
---
# The chip lever moved into statute, where the next administration inherits rather than writes

> Judgment: the chokepoint in advanced AI is physical — advanced accelerators moving toward Beijing. What changed in the last week is not the lever. It is the instrument holding it.

On 21 December Congress passed the Export Controls Modernization Act of 2026, a package expanding US controls on AI chips and compute [1]. On 27 December the President declined to sign it and declined to veto it, letting the bill become law without his signature [2].

> Judgment: read as policy news this is a story about chips. Read as institutional news it is a story about which branch of government holds the lever. Export controls imposed by agency rule can be rewritten by the next agency, on the next Tuesday. Export controls written into statute cannot be withdrawn by the department that drafted them.

> Judgment, not sourced fact: that boundary has limits worth stating plainly. A statute can be amended by a later statute, and the agency that implements it keeps real discretion over thresholds, licensing practice, and enforcement priorities. What has moved is the cost of reversal — from a signature to a legislative campaign — not the possibility of it.

## The five mechanisms that do the work

A Sidley summary of the Act lists five operative changes [3]:

- A new top tier of "restricted" chips, defined by two numbers: total processing performance (TPP) of 21,000 or more, or DRAM bandwidth of 6,500 GB/s or more. TPP is the export-control arithmetic that folds a chip's raw compute throughput and numerical precision into a single figure; DRAM bandwidth is how fast data can be shuttled into and out of the chip's working memory. Those two numbers are now the line between hardware you may buy and hardware you may not.
- Mandatory denial of export licences for any entity on the 1260H list — the Pentagon's published roster of companies it identifies as Chinese military companies. "Mandatory denial" means the licensing agency has no discretion to approve; the question is removed from the regulator's hands.
- Fifteen days' notice to Congress before any approval in the new tier can issue.
- A doubled statute of limitations — the window in which the government can bring an enforcement action is twice as long as before.
- Controls on remote access, which Sidley reads as reaching GPUs located inside the United States.

> Judgment: the third and fourth items change behaviour inside companies more than at the border. A 15-day notice period converts a routine administrative approval into a matter of legislative visibility, which is a different risk for anyone waiting on a licence. A doubled limitations window means a diligence decision made this quarter stays actionable for roughly twice as long — an argument for keeping records, not for shipping faster.

## The compliance surface is wider than the chip industry

Greenberg Traurig's framing of the Act is that it targets AI chips and compute but impacts all exporters — the obligations do not stop at companies that make silicon [4]. Baker McKenzie reports that the Act also imposes chip security requirements on designers and on data centres [5].

> Judgment: put those two together with the remote-access reading and the practical consequence is not about shipping boxes at all. If the control reaches a GPU sitting in a Virginia data centre, the regulated act is not the sale — it is someone in another country connecting to it over a network. For a team renting accelerators by the hour, the question stops being "where is my vendor" and becomes "who inside my own organisation, and which contractors, can reach this hardware." That is an access-control problem with export-law consequences, and most engineering organisations have never had to run one.

## The same subject arrived twice in six weeks

On 19 November the Bureau of Industry and Security — the Commerce Department bureau that administers US export controls — published an interim final rule in the Federal Register titled "Addressing Remote Access to Advanced Semiconductors" [6].

> Judgment: an interim final rule takes effect without the full notice-and-comment process — the fastest instrument an agency has, and the one most exposed to being unwound by whoever follows it.

Six weeks later, Congress wrote remote access into statute [3].

> Judgment: that sequence is the story. The executive branch was already moving on this exact subject by rule in November. Congress then did the same thing in a form that survives a change of administration unless Congress itself changes it — and the President, who opposed the bill, was left with neither signature nor veto as a useful move.

## Where the statute came from

On 2 December, Jensen Huang told lawmakers that Nvidia's chips had reached China [7]. On 8 December, a Chinese executive was charged in federal court with conspiracy to divert Nvidia technology [8]. The legislative response followed within three weeks [1].

> Judgment: the origin matters because it tells you what the law is optimised for. A statute born from a diversion prosecution is built to catch intermediaries and to punish the people who move hardware sideways — not to give a negotiator something to trade. Laws written against a criminal record do not get loosened by trade goodwill.

## The asymmetry

Trump said he would not veto the bill [9].

> Judgment: the President's preferred instrument in this area is the rule, and rules are reversible by his own successor or by his own next decision. Congress used the one instrument he cannot counter-sign. Whatever the administration's position on advanced-compute controls is over the next four years, the statutory floor now sits below it — and the thresholds, the denial list, and the notice period are all in the text rather than in a preamble someone can strike.

## What to change this quarter

> Judgment: three things follow from the text above, and none of them require a legal opinion first. Inventory which accelerators your people can reach over a network and from which countries — under the remote-access reading that inventory is a compliance artefact, not an ops diagram. Record the diligence behind every procurement decision, because the enforcement window is now roughly twice as long. And treat the 1260H list as a screening input in vendor onboarding rather than a news item, since mandatory denial removes the regulator's discretion and leaves no approval to wait for.

## What the Act does not do

> Judgment: it does not create chips, capacity, or power. Nothing here changes how many accelerators exist or what they cost to run; it changes who may ship them, to whom, and under what security conditions, and it raises the paperwork cost of every transaction that touches the restricted tier. The open variable is enforcement capacity, not statutory text — and a doubled limitations period is a bet that the government intends to spend more of it.

> Judgment: the physical input flow that constrains AI capability is now governed by a statute passed in the final days of a session, over the stated objection of the President, with a provision that reaches hardware inside the United States. If you buy compute, the durable change is not the policy. It is that the rules you operate under were written by a legislature rather than by an office, and unwinding them now requires the body that passed them.

## Sources

1. https://www.nextgov.com/artificial-intelligence/2026/12/congress-passes-ai-chip-export-controls-package/417940/
2. https://www.cnbc.com/2026/12/27/trump-chip-export-control-bill.html
3. https://www.sidley.com/en/insights/newsupdates/2026/12/congress-passes-new-ai-chip-export-controls-five-key-takeaways
4. https://www.gtlaw.com/en/insights/2026/12/us-congress-passes-sweeping-export-controls-modernization-act-of-2026-targeting-ai-chips-and-compute-but-impacting-all-exporters
5. https://sanctionsnews.bakermckenzie.com/the-export-controls-modernization-act-passes-congress-tighter-ai-chip-controls-chip-security-requirements-and-more/
6. https://www.federalregister.gov/documents/2026/11/19/2026-23529/addressing-remote-access-to-advanced-semiconductors
7. https://www.cnbc.com/2026/12/02/jensen-huang-nvidia-chips-china-testimony.html
8. https://www.cnbc.com/2026/12/08/nvidia-china-chips-ceo-doj.html
9. https://www.theguardian.com/us-news/2026/dec/27/trump-chip-export-sales-china-legislation
