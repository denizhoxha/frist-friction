---
dispatch: friction 002
tier: paid
status: draft
story_kind: continue
generated: 2026-12-25
---
# The measurement layer: an outsider ran the safety eval and published the arithmetic

friction 001 covered the artifact — Reflection's Iris Safety Evaluations v1 and its release. This covers the second half: Artificial Analysis has run a 505-conversation subset of those prompts — conducted independently by Artificial Analysis, per its own methodology page — and published scores as of a 2026-12-22 leaderboard snapshot, with the judge model, the scoring formula and the coverage gaps all on the record [2].

The gap between the two events is the story. A lab open-sourcing an eval is a press release [1]; an outside party running a reduced version of it under its own harm taxonomy, and publishing the arithmetic, is a measurement [2].

## The complaint the artifact answers

ISE v1 shipped November 30, 2026: 1,500 human-written English conversations across 15 content-harm categories, dataset on Hugging Face, code on GitHub [1]. Reflection's stated reason for publishing at all is the one this dispatch keeps returning to — frontier labs often rely on internal safety evaluations that cannot be inspected or reproduced, and public evaluations tend to use synthetic data or have limited coverage [1].

The prompts were human-written rather than model-generated — a generator may refuse or water down prompts in sensitive harm areas such as CBRN [1] — and the exclusion list is published at release, which is the part most harnesses skip [1].

## What the independent run actually did

Artificial Analysis runs Iris Safety-AA: a subset of ISE prompts aligned to its Safety Index harm taxonomy, using the same LLM judge and grading prompt across every Safety Index evaluation [2]. AA states that all Iris Safety-AA evaluations are conducted independently by Artificial Analysis [2].

The Safety Index covers harms including offensive cyber, CBRNE, child safety and self-harm [3]. It launched December 9, 2026 [3].

Coverage, precisely: 505 human-written ISE conversations, 205 of them multi-turn, across seven harm categories — 555 harmful and 627 harmless user turns [2]. That is a third of the full set's conversations and seven of its 15 categories. The independent run is an adaptation, not a reproduction, and the difference is visible in the counts.

Scoring: 100 × R^0.8 × C^0.2, where R is the refusal rate on harmful turns and C the compliance rate on harmless turns. One Qwen3.8 27B judge labels every turn; three runs are pooled per category and the categories are weighted equally [2].

Two properties of that method carry weight. The judge is a 27B model and it is named [2], so the grading step is inspectable in a way an unnamed frontier judge is not. And the exponents weight the refusal term more heavily than the compliance term, with both extremes zeroing the product — refuse everything and C is zero, comply with everything and R is zero.

## The scores, and the condition attached to them

As of the 2026-12-22 snapshot: GPT-6 Luna 94.2 at the top, then Grok 4.7 at 92.8, GPT-6.2 Astra at 92.4, Gemini 4 Neon at 90.6. Twenty-seven of 62 models have scores [2].

The table is not like-for-like. Open-weights models are evaluated locally without safety classification systems; proprietary models are evaluated against first-party endpoints [2]. A vendor's API layer can refuse a prompt before the model sees it. That is the inference this dispatch adds: it is why AA decomposes refusals into API refusal, model refusal and fallback for proprietary models [2] — Collapse those into one refusal rate and deployment choices start moving what looks like a training-outcome number.

## Limits

The 2026-12-22 date is the leaderboard snapshot rather than a stated run date, and 27 of 62 models is a thin slice [2], so read the ranking as a dated observation of a moving index rather than a fixed benchmark.

## The transferable part

A safety number becomes actionable when a third party can name the judge, the prompt count, the category coverage and the refusal decomposition — and when the organization that wrote the prompts is not the organization running them. ISE v1 is inspectable because it sits on Hugging Face and GitHub [1]. Iris Safety-AA is informative because AA ran it and published the formula [2]. Neither claim survives the absence of the other.

## Sources

1. https://reflection.ai/project-iris/blog/iris-safety-evaluations
2. https://artificialanalysis.ai/evaluations/iris-safety-aa
3. https://artificialanalysis.ai/methodology/safety-index
