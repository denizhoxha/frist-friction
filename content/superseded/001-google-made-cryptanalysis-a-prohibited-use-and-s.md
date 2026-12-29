---
dispatch: friction 001
tier: free
status: draft
story_kind: new
generated: 2026-12-28
---
# Google's cryptanalysis ban isn't just terms of service — it's in the model

On December 27, 2026, Google DeepMind said it began rolling out safeguards on its newest Gemini models — which it names Carbon and Neon — to prevent their use in breaking widely used cryptographic schemes, weakening the assumptions those schemes rest on, or narrowing the gap between computational complexity classes in ways that affect cryptography [1]. Cryptanalysis is simply the attack side of encryption: finding the shortcut that turns protected traffic or signatures into something breakable.

The second and third blocked uses matter more than the first. Encryption is not usually broken by factoring one key; it is broken by finding a better method that makes a whole family of schemes cheaper to attack. DeepMind's stated reason is that "recent progress in cryptanalysis … shows that some widespread cryptographic schemes are not as secure as previously thought against an attacker using AI or a quantum computer," and that AI use in cryptanalysis is "rapidly accelerating" the risk [1].

The trigger was external and dated. DeepMind grounds the move in a December 2 advisory from the NSA, the Cybersecurity and Infrastructure Security Agency, and the Office of the National Cyber Director urging faster migration to post-quantum cryptography — encryption built to resist quantum computers — and says Google joined seven other AI labs and internet companies in a joint pledge supporting that transition [1]. DeepMind also says it is amending its Generative AI Prohibited Use Policy to make explicit that using its models to reduce the security of widely used cryptography is prohibited, following "extensive discussions with defenders and engagement with the U.S. government" [1].

The enforcement mechanism is the part to notice: the rule is not only terms-of-service text, it is implemented in the model, which now refuses. DeepMind frames this as a prohibited-use action "consistent with our existing restrictions on risks such as cyberattacks and chemical, biological, radiological, or nuclear (CBRN) misuse," not as a capability threshold being crossed [1]. Its Frontier Safety Framework — the separate protocol that grades model capabilities and sets graded mitigations when a threshold is met — was last revised to version 3 in September 2025 [4].

The carve-outs are what make this shippable rather than a blanket ban. Defenders may still port code to post-quantum cryptography, run security reviews, rewrite systems for stronger security, and perform defensive operations; researchers keep textbook cryptography and cryptanalysis study and proof generation/checking, including AlphaProof Code's formal verification of the Signal messaging protocol — machine-checked proof that code meets a stated specification [1].

DeepMind concedes the failure mode up front: "AI-based guardrails for dual-use operations such as cryptanalysis can occasionally result in unnecessary refusals," and it says it is refining the safeguards to reduce false positives [1]. For a working security team, an unnecessary refusal is a migration or audit task that silently fails — an availability problem, not just a policy one. Legitimate defenders are pointed to the Fairwind Program, which describes putting Google's dedicated Gemini cyber models directly into the hands of high-priority defenders including critical infrastructure operators [2]. Carbon and Neon are shipped product names, not leaked codenames: Google's November 2026 recap lists the launch of Gemini 4 Neon, Carbon, and Hydrogen [3].

> Judgment: the durable content here is the carve-out list, not the ban. A prohibition without an enumerated defender path just relocates the work to whoever refuses less; a prohibition with one converts a compliance document into an access queue. Google shipped both in one post, and named the queue.

> Judgment: for anyone who owns cryptographic systems, the practical read is that the migration clock now has a second hand on it. The December 2 advisory moves the clock because quantum computers are approaching; DeepMind's claim that AI is accelerating cryptanalysis moves it because the search for classical breaks is getting cheaper. Both point the same direction, and neither is reversible by policy.

What to watch is the false-positive rate, since that is where this either becomes infrastructure or becomes an annoyance. DeepMind has admitted refusals are over-broad and has committed to tightening them [1]; the test is whether porting to post-quantum cryptography and running security reviews stay frictionless in practice, or whether teams quietly route that work elsewhere. The second thing to watch is whether the carve-outs and the model-level guardrail stay coupled — a usage rule can be rewritten in an afternoon, and the guardrail is what makes the rule real.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
2. https://deepmind.google/fairwind-program/
3. https://blog.google/innovation-and-ai/technology/ai/google-ai-updates-november-2026/
4. https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/strengthening-our-frontier-safety-framework/frontier-safety-framework_3.pdf
