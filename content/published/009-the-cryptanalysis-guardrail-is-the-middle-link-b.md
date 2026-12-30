---
dispatch: friction 009
tier: free
status: draft
story_kind: continue
generated: 2026-12-29
---
# The carve-out list is the guardrail

Google DeepMind has published something rare: a frontier lab writing down, in public, how it enforces a hard limit on its own models. Its Generative AI Prohibited Use Policy now names cryptanalysis — the technical work of finding weaknesses in encryption — as prohibited, and safeguards are rolling out on its newest models [1].

The target is specific. The post says the guardrails exist to stop Gemini, Google's model family, from breaking widely used cryptographic schemes, or from making the underlying math problems easier to solve, because a working attack on that math would break the encryption banks, governments and software updates currently rely on [1]. The timing is not abstract: the post cites a December advisory from three US agencies — the NSA, CISA, the civilian cyber-security agency, and the Office of the National Cyber Director — urging faster migration to post-quantum encryption, meaning encryption designed to resist future quantum computers, and says Google joined a joint pledge by AI labs and internet companies to support the move [1].

DeepMind also publishes what stays allowed: porting code to post-quantum cryptography, security reviews, defensive security operations, textbook study of cryptography and cryptanalysis, and generating or checking mathematical proofs. It says the guardrails will occasionally block legitimate work, and that it is refining them to reduce those false positives — blocks that hit allowed use rather than prohibited use [1].

> Judgment: the carve-out list is the product. "Don't use our models for cryptanalysis" is unenforceable until a lab says which legitimate work remains fine, so the procurement question is narrower and harder than whether a policy exists: does the vendor document what its guardrails actually block, or only what they forbid? A published prohibition plus a published carve-out list is a control you can build on — you can write your internal policy to match a published one. An unpublished one is a term you take on faith and discover in production. Watch two things: whether other labs publish enforcement detail rather than just prohibitions, and whether DeepMind's false-positive rate holds up when real security teams push against it.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
