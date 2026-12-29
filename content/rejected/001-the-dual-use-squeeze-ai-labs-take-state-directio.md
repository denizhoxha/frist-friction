---
dispatch: friction 001
tier: paid
status: draft
story_kind: new
generated: 2026-12-28
---
# The answerable half of AI vendor diligence

On 27 December 2026, Google DeepMind said it has begun rolling out dedicated cryptanalysis safeguards on its latest Gemini models — restrictions that stop the models being used to break widely used cryptographic schemes, weaken the mathematical assumptions those schemes rest on, or narrow the gap between problems computers find easy and problems they find hard in ways that affect cryptography [1].

Digital Trends reported that Anthropic had been running a Claude Desktop "device check" to identify resellers — people buying access at scale to flip it — and that the check was disabled only after it was noticed [6].

> Judgment: neither announcement mentions the other, and both are about the same layer — who decides what an AI system is allowed to do, and who is told about it.

## What DeepMind restricted, and what it left open

Cryptanalysis is the practice of attacking encryption — trying to recover the readable content of a message without holding the key. DeepMind's stated reason is that recent progress shows some widely used schemes are not as secure as previously thought against an attacker using AI or a quantum computer, and that "the use of AI in cryptanalysis is rapidly accelerating the risk of breaking widely used cryptography" [1].

The restriction is voluntary and externally shaped. DeepMind says the change followed "extensive discussions with defenders and engagement with the U.S. government," and that it will update its Generative AI Prohibited Use Policy to make it explicit that using its models to reduce the security of widely used cryptography is prohibited [1].

The scoping is narrower than a blanket ban. Defenders may still use Gemini to port code to post-quantum cryptography — replacement algorithms designed to resist quantum attack — use cryptographic libraries, run security reviews and defensive security operations, and students may study cryptography and cryptanalysis. DeepMind acknowledges that guardrails on dual-use work — technology usable for both attack and defence — "can occasionally result in unnecessary refusals," and points to its Fairwind Program for working with cyberdefenders [1].

> Judgment: the carve-out list is the most informative part of the post. A lab that had simply decided to close the category would not have published exceptions. A lab publishes exceptions when it expects to be judged from two directions at once — by government on the risk, and by its own paying security customers on the friction.

## The clock underneath the announcement

DeepMind dates the trigger to a 2 December advisory from the NSA, CISA and the Office of the National Cyber Director urging accelerated migration to post-quantum encryption, and says Google joined seven other AI labs and internet companies in pledging efforts to support the transition [1].

CISA's post-quantum initiative page confirms the multi-agency character, describing guidance that highlights "the urgent need for organizations and governments to begin transitioning to post-quantum cryptography to protect sensitive data, authentication systems, and critical assets from emerging quantum computing threats" [4].

> Judgment, not sourced fact
