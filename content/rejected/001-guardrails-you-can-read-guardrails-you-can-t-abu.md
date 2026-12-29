---
dispatch: friction 001
tier: free
status: draft
story_kind: new
generated: 2026-12-28
---
# The carve-out list is the guardrail

Google DeepMind has published something rare: a frontier lab writing down, in public, how it enforces a hard limit on its own models. Its Generative AI Prohibited Use Policy now names cryptanalysis — the technical work of finding weaknesses in encryption — as prohibited, and safeguards are rolling out on its newest models [1].

The target is specific. The post says the guardrails exist to stop Gemini from breaking widely used cryptographic schemes, or from making the underlying math problems easier to solve, because a working attack on that math would break the encryption banks, governments and software updates currently rely on [1]. The timing is not abstract: the post cites a December advisory from the NSA, CISA and the Office of the National Cyber Director urging faster migration to post-quantum encryption — encryption designed to resist future quantum computers — and says Google joined a joint pledge by AI labs and internet companies to support the move [1].

DeepMind also publishes what stays allowed: porting code to post-quantum cryptography, security reviews, defensive security operations, textbook study of cryptography and cryptanalysis, and generating or checking mathematical proofs. It says the guardrails will occasionally block legitimate work, and that it is refining them to reduce those false positives [1].

> Judgment: the carve-out list is the product. "Don't use our models for cryptanalysis" is unenforceable until a lab says which legitimate work remains fine. Publishing the allowed-use list alongside the prohibition, and admitting its own false-positive rate, is what turns a rule into something a security team can plan against — you can only write your internal policy to match a published one.

Anthropic publishes a usage policy too; its current version is dated October 8, 2026, and is background here rather than news [2].

> Judgment: every frontier lab now has a usage policy, so having one is not a differentiator. The procurement question is narrower and harder: does the vendor document what its guardrails actually block, or only what they prohibit? A published prohibition with a published carve-out list is a control you can build on. An unpublished one is a term you take on faith and discover in production. DeepMind answered the first question in public; the industry's default is still the second.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
2. https://www.anthropic.com/news/2026-usage-policy-update
