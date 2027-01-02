---
dispatch: friction 018
tier: free
status: draft
story_kind: new
generated: 2027-01-02
---
# Cents per run: Microsoft puts a cost-optimized security specialist into production

The constraint on AI-driven cyber defense is no longer whether a model can find a software vulnerability. It is what it costs to ask a million times. MAI Cyber 2 Flash is a specialist model — built narrow for security work, not a general assistant handed a security prompt — that Microsoft says reaches near-frontier vulnerability-discovery performance at roughly 5–11% of frontier inference cost, the per-call price of renting a large general model [1]. Frontier means the biggest general-purpose models from the leading labs. Vulnerability discovery means finding flaws in software before someone else does.

Microsoft's launch post is titled for the tradeoff: "Leading security. Lower cost." [2] The model is not a research preview — it is deployed automatically into MDASH, Microsoft's multi-model agentic security system [1]. Agentic means the model works in a loop, reading code and running checks rather than answering a single prompt; MDASH is the harness that spreads that work across several models instead of betting on one.

Microsoft's security blog reports the system topped a leading industry benchmark in May 2026 [3]. Microsoft publishes a model card for MAI Cyber 2 Flash [4] and a separate data summary [5] — the two documents that state what a model was trained on and how it was scored.

> Judgment: the arithmetic is the story. At frontier prices, a security team samples — scan the critical repositories, run weekly, triage ruthlessly. At 5–11% of that, the same budget buys continuous coverage of the whole estate, and a model that is right one time in ten becomes useful because volume compensates for precision. It also means the purchase decision largely disappears: a model that switches itself on inside a harness you already run is a change in what your tooling does, not a new procurement. The metric to demand from any vendor making this pitch is cost per confirmed finding, not benchmark score — a score the vendor publishes, versus findings your analysts actually pay to triage.

The optimization target is visible in the product line. Microsoft put an earlier specialist, MAI Cyber 1 Flash, inside MDASH first [6], then shipped 1.1 Flash on an explicitly cost-shaped pitch: "sharper findings and fewer tokens" [7]. Tokens are the billable units of model output; fewer of them means a smaller invoice for the same work.

The other side of the ledger moved too. CyberWarBench is a third-party benchmark that scores AI agents on both offense and defense [8]. TNW reported that DeepSeek topped it, with a full run costing 23 cents [9]. That run is an intrusion chain — the entire sequence an attacker needs, from initial access through to the objective, executed end to end by an agent.

> Judgment: a 23-cent intrusion chain is the same cost collapse pointed the other way. Cheap offense is not a defender's dividend. It compresses both sides simultaneously, so the advantage goes to whoever can run the most checks per dollar, not to whoever owns the single best model.

Watch the discount rather than the launch. Microsoft has priced this through May 2027 [1], which makes the durable number the one that arrives after the promotional window closes — and makes the claim worth testing now, while it is cheap. Whether near-frontier performance transfers to your own codebase is testable in a week, and it is a better use of that week than reading another benchmark table.

## Sources

1. https://www.microsoft.com/en-us/security/blog/2026/12/31/changing-the-economics-of-agentic-cybersecurity-with-mai-cyber-2-flash/
2. https://microsoft.ai/news/introducing-mai-cyber-2-flash/
3. https://www.microsoft.com/en-us/security/blog/2026/05/12/defense-at-ai-speed-microsofts-new-multi-model-agentic-security-system-tops-leading-industry-benchmark/
4. https://microsoft.ai/pdf/MAI-Cyber-2-Flash-Model-Card.pdf
5. https://microsoft.ai/pdf/MAI-Cyber-2-Flash-Data-Summary.pdf
6. https://microsoft.ai/news/introducing-mai-cyber-1-flash-inside-mdash/
7. https://microsoft.ai/news/mai-cyber-1-1-flash/
8. https://www.cyberwarbench.com/
9. https://thenextweb.com/news/deepseek-hacking-benchmark-cyberwarbench-23-cents
