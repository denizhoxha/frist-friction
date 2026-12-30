---
dispatch: friction 012
tier: free
status: draft
story_kind: continue
generated: 2026-12-30
---
# The carve-out list is the guardrail

Google DeepMind has added cryptanalysis — the work of finding weaknesses in encryption — to the prohibited-use list for Gemini, the model family Google builds. The post follows a December advisory from the NSA (US signals-intelligence agency), CISA (the agency that sets security guidance for critical infrastructure) and the White House Office of the National Cyber Director urging faster migration to post-quantum encryption — encryption built to resist future quantum computers [1].

The stated reason is concrete. The guardrails, the filters that block requests, exist to stop Gemini from breaking widely used cryptographic schemes or from making the underlying math easier to solve, because a working attack on that math would break the encryption banks, governments and software updates currently rely on. DeepMind says it also joined a joint pledge by AI labs and internet companies to support the migration [1].

The part a practitioner can act on is the carve-out. Porting code to post-quantum cryptography, security reviews, defensive security operations, textbook study of cryptography and cryptanalysis, and generating or checking mathematical proofs all remain permitted; the post concedes the guardrails will sometimes block legitimate requests, and says DeepMind is refining them to cut those false positives [1].

> Judgment: the carve-out list is the product. "Don't use our models for cryptanalysis" is unenforceable until a lab says which adjacent legitimate work stays fine. A security team can only write its internal policy to match a published one; a prohibition with no stated boundary is a rule you cannot test.

Anthropic's usage policy — the document that sets what you may not do with its models — has a current version dated October 8, 2026, and is written as a prohibition list: it enumerates the uses its models may not be put to. That page contains no allowed-use list [2].

> Judgment: a policy page and a research post are different genres, so this is not a like-for-like comparison, and two documents cannot tell you what an industry does. What they do show is that the disclosure bar is uneven, and the procurement question is narrow: does the vendor document what its guardrails actually block, or only what they prohibit? Watch whether the next capability restriction arrives with a boundary list attached, or as a bare prohibition you first meet in production.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
2. https://www.anthropic.com/news/2026-usage-policy-update
