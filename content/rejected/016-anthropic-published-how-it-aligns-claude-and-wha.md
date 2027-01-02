---
dispatch: friction 016
tier: free
status: draft
story_kind: new
generated: 2026-12-31
---
# Anthropic's constitution now tells Claude how to behave inside someone else's agent pipeline

Anthropic has updated the constitution — the standing document handed to Claude during training that sets out what it should value and how it should behave — to version 2 [2]. The version number is the point: a document with a version can be diffed, quoted in a contract, and cited in an incident review, where a blog post cannot.

The section worth reading governs AI R&D — research and development on AI systems themselves — carried out with multiple agents. Its subject is a specific configuration: Claude acting as one of several autonomous agents, meaning several AI systems taking actions across steps in parallel rather than answering one prompt at a time, on work whose object is building AI models [2]. The wording above is my paraphrase, not the document's; the section is short enough to read in the original.

> Judgment: this is the part of the release with the longest shelf life. Method claims age badly and get revised quietly; a standing instruction about how Claude behaves when it is one node inside a multi-agent system is a governance artifact. Note what it is not: it is language in a document the model is trained against, not a switch a customer can flip or audit from outside. That gap is exactly why it will end up in procurement paperwork and incident reviews as though it were a commitment.

A companion post, "Sharing our current approach to aligning Claude," describes how Anthropic decides what Claude should be — alignment being the work of making a model want what its builders intend, not merely say it [1]. A dated AI R&D Risk Update sets out Anthropic's assessment of the specific case of AI systems being used to build AI systems [3].

> Judgment: three documents, one vendor, one release — that is a stack, not corroboration, and it should be read that way. What makes it useful is that each is checkable on its own terms: the methods post says how Anthropic decides what Claude should be, the constitution says what Claude is told to be, and the risk update says where Anthropic thinks the failure mode lives. If you run agent pipelines, the questions to send are narrow and separate: which section of the constitution governs multi-agent work, what the risk update counts as in-scope use, and whether any usage restriction reaches your setup.

> Judgment: the thing to watch is the next version number. Publishing conduct rules for multi-agent AI R&D while that configuration is still uncommon is cheap; the cost arrives when someone else's architecture tests them first. Diff the next version against this one and see whether the section tightens or gets moved out into a usage policy — that movement is the tell.

## Sources

1. https://www.anthropic.com/research/aligning-claude
2. https://www.anthropic.com/news/updating-claudes-constitution
3. https://assets.claude.com/5138206ba4bff1f425c849a6198b806a4d962ad5.pdf
