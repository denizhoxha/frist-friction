---
dispatch: Signals #001
tier: free
status: draft
theme: agents
sources_file: data/fetched-sources.json
---

# Dispatch #001 — Signals: Agents are hitting the reliability wall

> *firstfriction.com — AI signals with receipts. Every claim cites a fetched source.*

Four posts landed on Hugging Face within the past quarter ([1](https://huggingface.co/blog/recall-eval), [2](https://huggingface.co/blog/microsoft/thinkingbox)), and they circle the same failure: agents that claim success they cannot prove.

**Memory that can be tested.** Hugging Face introduced recall-eval, a benchmark that asks whether an agent's memory can actually find the answer later — with six transcript sets in three languages and questions that don't give away the answer ([huggingface.co/blog/recall-eval](https://huggingface.co/blog/recall-eval), fetched 2026-12-23).

**Success claims that don't survive contact with the database.** Microsoft's ThinkingBox post is titled "The Agent Said It Was Done. The Database Disagreed." Its framing: a tool call is not an outcome, and one success is not reliability ([huggingface.co/blog/microsoft/thinkingbox](https://huggingface.co/blog/microsoft/thinkingbox), fetched 2026-12-23).

**Evaluation as discipline, not afterthought.** A separate HF guide walks through building and maintaining agentic evaluations — including "bitter lessons" about benchmarks that are wrong, contamination vs. saturation, and why public review is essential for correcting them ([huggingface.co/blog/agentic-evals](https://huggingface.co/blog/agentic-evals), fetched 2026-12-23).

**Making agents cheaper to run, not just smarter.** HF released Qwen4 harness adapters: a single LoRA adapter for efficient agentic coding at every reasoning level ([huggingface.co/blog/qwen4-harness-adapters](https://huggingface.co/blog/qwen4-harness-adapters), fetched 2026-12-23).

> **Our take (opinion, not reported fact):** the interesting signal isn't any one post — it's that eval, verification, and cost-control all arrived within weeks of each other. That's what a field looks like when it moves from demos to production.

---

## Sources

1. Can Your Agent's Memory Find the Answer? Introducing recall-eval — https://huggingface.co/blog/recall-eval (fetched 2026-12-23)
2. The Agent Said It Was Done. The Database Disagreed. — https://huggingface.co/blog/microsoft/thinkingbox (fetched 2026-12-23)
3. How to build and maintain an agentic evaluation — https://huggingface.co/blog/agentic-evals (fetched 2026-12-23)
4. The finest Qwen4 harness adapters — https://huggingface.co/blog/qwen4-harness-adapters (fetched 2026-12-23)
