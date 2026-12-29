---
dispatch: friction 009
tier: free
status: draft
story_kind: new
generated: 2026-12-29
---
# DeepMind made "don't help break encryption" a model-level rule. The carve-out list is the product.

Google DeepMind published "Dedicated cryptanalysis safeguards for Gemini" on December 27, 2026, announcing safeguards rolling out on its latest Gemini models, which it names as Carbon and Neon [1].

Cryptanalysis — the work of finding exploitable flaws in encryption — has been pulled out of the general cyber-misuse category and given a rule of its own: DeepMind says it will update its Generative AI Prohibited Use Policy to state explicitly that using its models to reduce the security of widely used cryptography is prohibited [1]. The prohibition covers three distinct things: breaking widely used cryptographic schemes; weakening the hardness assumptions — the math problems assumed too expensive to solve — that modern encryption rests on; and narrowing the gap between computational complexity classes, the categories that sort problems by how their difficulty grows, in ways that bear on cryptography [1].

> Judgment: A policy page tells you what a lab forbids. A model-level safeguard tells you what the model will actually do. Moving cryptanalysis from the first to the second is the substantive change, because the second fires whether or not the developer read the policy.

The timing is not abstract. DeepMind ties the move to a December 2 advisory from the NSA, CISA, and the Office of the National Cyber Director urging accelerated post-quantum migration — replacing today's public-key encryption with standards designed to survive a quantum computer — and says it joined seven other AI labs and internet companies in a pledge supporting that transition [1]. Its own risk framing is blunt: "the use of AI in cryptanalysis is rapidly accelerating the risk of breaking widely used cryptography" [1].

The part developers should read twice is the carve-out list. Porting code to post-quantum cryptography, securing software with cryptographic libraries, running security reviews, rewriting parts of a system for stronger security, and performing defensive security operations are all stated as still supported [1]. On the research side, educational and textbook study of cryptography and cryptanalysis algorithms is carved out, along with generating and checking mathematical proofs — DeepMind points to its AlphaProof Code work formally verifying the Signal protocol, meaning mathematically proving properties of the code rather than just testing it [1].

> Judgment: This is a boundary drawn for a working population, not a press release. The carve-outs map onto what a security engineer does across an ordinary week — migrate, review, harden, verify — which means DeepMind has decided the useful form of cryptanalysis is defensive and the prohibited form is offensive.

DeepMind expects the guardrails to affect "a limited number of very specific requests" [1], and it concedes the harder half: AI-based guardrails for dual-use work "can occasionally result in unnecessary refusals," and the company says it is refining them to reduce false positives — legitimate requests wrongly turned down [1].

Independent work suggests the underlying concern is not hypothetical. A November 2026 preprint on the IACR archive, the cryptography research community's own repository, reports that LLM agents — AI models that can take multi-step actions on their own — "have begun uncovering genuine flaws in public competitions" in cryptography, while noting that general-purpose coding agents remain brittle at cryptanalysis [2]. A separate paper on arXiv proposes "Post-AI Cryptography," a research paradigm for systems built on the assumption that adversaries will use AI to discover, optimize, and operationalize cryptanalytic methods [3].

> Judgment: Those two findings pull in opposite directions and both are true — agents find real flaws, and they are still bad at this. That is precisely the profile that produces a refusal-heavy guardrail: the capability is real enough to regulate, and noisy enough to misfire.

> Judgment: Plan for the false positives, not the prohibition. If your product touches cryptography at all — a post-quantum migration, a library integration, a security review, a proof — expect Gemini to refuse legitimate requests, and build a retry-and-escalate path instead of assuming the carve-outs get recognized on the first attempt. Two things are worth watching: whether DeepMind publishes any capability benchmark defining what "breaking widely used cryptography" means in practice, and whether the carve-out list survives contact with a real classifier. The first does not exist today, and its absence is what makes the second unpredictable.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
2. https://eprint.iacr.org/2026/3050
3. https://arxiv.org/pdf/2612.00760v1
