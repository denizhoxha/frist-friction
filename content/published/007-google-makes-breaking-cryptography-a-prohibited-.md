---
dispatch: friction 007
tier: free
status: draft
story_kind: new
generated: 2026-12-28
---
# Google makes cryptanalysis a prohibited use — and begins rolling out model-level guardrails in the same post

On December 27, 2026, Google DeepMind published "Dedicated cryptanalysis safeguards for Gemini." Cryptanalysis is the work of breaking encryption — finding weaknesses in the mathematics that protects data in transit and at rest. DeepMind's stated position is that recent progress shows some widely used schemes are not as secure as previously assumed against an attacker using AI or a quantum computer, and that AI use in cryptanalysis is rapidly accelerating that risk [1].

The post then does two separate things, which is why it is worth reading.

**The policy.** DeepMind is updating its Generative AI Prohibited Use Policy — the terms document that says what you may not do with its models — to state explicitly that using its models to reduce the security of widely used cryptography is prohibited, consistent with existing restrictions on cyberattacks and on chemical, biological, radiological and nuclear misuse [1].

**The deployment.** It has begun rolling out model-level safeguards on its latest Gemini models — presently Carbon and Neon, named without a generation number — to prevent using Gemini to break widely used cryptographic schemes, weaken the hardness assumptions cryptography rests on (the math problems assumed too expensive to solve, like factoring large numbers), or narrow the gap between computational complexity classes in ways that affect cryptography [1].

> Judgment: These are different instruments and they fail differently. A prohibited-use clause is a contract term — enforceable against you as a customer. A model-level safeguard is runtime behavior — it fires whether or not you read the terms, and it misfires on people doing legitimate work. Shipping both in one post is the more expensive commitment, because the second one is where the complaints actually land.

**What you keep.** DeepMind enumerates the carve-outs rather than leaving them to inference: defenders may still port code to post-quantum cryptography (replacement encryption standards built to resist quantum computers), secure software with cryptographic libraries, conduct security reviews, rewrite systems for stronger security, and perform defensive security operations. Academic users retain educational and textbook study of cryptography and cryptanalysis algorithms, plus help generating and checking mathematical proofs — with AlphaProof Code's formal verification of the Signal protocol, a messaging protocol whose security rests on machine-checked proofs, offered as the example [1].

> Judgment: Read the carve-out list, not the prohibition. The prohibition tells you what an attacker cannot do. The list tells you what your own security team can still ask a model to do — and for almost every organization that work is migration and review, not breaking.

**The concession.** DeepMind acknowledges that AI-based guardrails for dual-use operations — capabilities useful for both attack and defense — can occasionally produce unnecessary refusals, says it is continuously refining safeguards to reduce those false positives, and points to its Fairwind Program for working with cyberdefenders [1].

> Judgment: The false-positive admission is the most operationally useful sentence in the post. If you build on these models, an over-broad refusal on a crypto-adjacent prompt is a stalled project and a support ticket, not an abstraction. "We are refining" is a promise you can hold a vendor to; ask what the refusal rate is.

**Why now.** The post attributes urgency to a December 2 advisory from the NSA, CISA and the Office of the National Cyber Director urging accelerated migration to post-quantum encryption, and states that Google joined seven other AI labs and internet companies in pledging to support that transition [1]. The migration is the story: the encryption protecting current traffic has a known expiry date, and the labs are being asked to help move the world off it before that date arrives.

**The pattern.** This lands inside a dense run of Google security publications. On December 16 it described Gemini Titanium as a frontier cybersecurity model for vulnerability discovery, patching and red teaming — authorized simulated attacks run to find weaknesses before an adversary does [2]. On December 21, DeepMind published an early assessment of a built-in security oversight agent combining AI reasoning, code-based rules and Google security tools [3]; Google's own write-up describes it as an active defense that inspects an agent's actions before they run [4]. Separately, DeepMind's Gemini Helium Safety & Security Report describes a Frontier Safety Framework of protocols for severe risks from high-impact capabilities, and reports that a Material Capability Change assessment found Helium showed no meaningful new capabilities or material performance increases relative to Gemini Argon [5].

> Judgment: Nothing in the cryptanalysis post is a capability benchmark — no attack success rates, no schemes broken. It is a statement about controls, which is checkable in a way that capability claims are not. Set against the Helium report, the posture is consistent: capability gains are measured in one document, restricted-use domains are governed in another, and the guardrail ships with the announcement rather than after an incident.

> Judgment: what to watch — whether these safeguards extend past Carbon and Neon to the rest of the fleet, whether DeepMind publishes anything quantitative about false refusals, and whether the December 2 government advisory produces the same pairing — a written prohibition plus deployed guardrails — rather than a policy line alone.

## Sources

1. https://deepmind.google/blog/dedicated-cryptanalysis-safeguards-for-gemini/
2. https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-titanium-frontier-cyber-defense/
3. https://deepmind.google/blog/bringing-real-time-security-oversight-to-ai-agents/
4. https://blog.google/innovation-and-ai/models-and-research/google-deepmind/security-oversight-ai-agents/
5. https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_safety_report.pdf
