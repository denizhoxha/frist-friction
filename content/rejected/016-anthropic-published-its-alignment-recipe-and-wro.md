---
dispatch: friction 016
tier: free
status: draft
story_kind: new
generated: 2026-12-31
---
# Anthropic's constitution now tells Claude how to behave inside someone else's agent pipeline

The durable part of Anthropic's December alignment release is not the methods post. It is a revision to the standing document handed to Claude during training that sets out what it should value and how it should behave — the constitution [2].

The methods post, "Sharing our current approach to aligning Claude," describes how the company aligns its models — alignment being the work of making a model want what its builders intend, not merely say it [1].

> Judgment: the release is not notable for disclosure. It is notable that alignment now exists as artifacts with version numbers and dates — a methods account, a numbered constitution, dated risk updates — that can be compared against the next release instead of taken on trust. That is the standard to hold vendors to.

The section with the longest tail is in version 2 of the constitution. It covers a case the earlier version did not: Claude operating as one of several autonomous agents — multiple AI systems taking actions across steps in parallel rather than answering one prompt at a time — while the work in front of them is the development of AI models [2].

> Judgment: this is the part Anthropic can least take back. Method claims age badly and get revised quietly; a standing rule for how Claude behaves inside other people's agent pipelines is a governance artifact. Note what it is not: it is an instruction to the model, not a switch a customer can flip or audit from outside. That is precisely why it will end up in procurement paperwork, cited in incident reviews, and treated as a commitment. Publishing it while multi-agent AI development is still rare is the cheaper option.

A December Alignment Risk Update accompanies the release [3].

A separate December AI R&D Risk Update covers the same ground for the specific case of AI systems being used to build AI systems [4].

The day before the release, CNBC reported that Anthropic intends to block Claude from being used to pretrain new AI models — pretraining being the expensive first stage of building a model on large volumes of data [5].

> Judgment: read the three documents as one policy. The methods post says how Anthropic decides what Claude should be; the constitution says what Claude is told to be; the AI R&D risk update says where Anthropic thinks the next failure mode lives. If you run agent pipelines, the questions worth sending are narrow: which section of the constitution governs multi-agent work, what the AI R&D risk update counts as in-scope use, and whether any usage restriction reaches your setup. Watch the next constitution version — the multi-agent section is the only part of this release describing behavior in a setting Anthropic does not control, and the one most likely to be tested by someone else's architecture before Anthropic revises it.

## Sources

1. https://www.anthropic.com/research/aligning-claude
2. https://www.anthropic.com/news/updating-claudes-constitution
3. https://assets.claude.com/3199356bf2d4d9dcf89f3d15d1eea9c3e40e2d40.pdf
4. https://assets.claude.com/5138206ba4bff1f425c849a6198b806a4d962ad5.pdf
5. https://www.cnbc.com/2026/12/20/anthropic-ai-claude.html
