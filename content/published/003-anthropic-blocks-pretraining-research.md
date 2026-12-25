---
dispatch: friction 003
tier: free
status: draft
story_kind: new
generated: 2026-12-25
---
# Anthropic will block pretraining research inside Claude — and wants a law to bind everyone else

Anthropic will now refuse, inside its own product, to help with the first stage of building a frontier language model. Sam McCandlish — a co-founder and the company's Responsible Scaling Officer, the executive charged with capability safety thresholds — wrote that starting with the next Opus release (Opus being Anthropic's most capable model line), Claude will block research on LLM pretraining: the stage where a model is fed enormous text corpora to form its base capabilities [1]. Data, tokenizers (the components that split text into the units a model counts in), architectures, optimizers and scaling studies are all in scope, at every model size [1].

The perimeter is narrow, which matters if you plan to build near it. Non-LLM machine learning — financial models, recommendation systems — is not targeted [1]. Blocked users are told, and can continue on an earlier Claude model [1]. That visibility is the repair of a mistake Anthropic concedes it made: in June it shipped a safeguard that quietly weakened Claude's answers about AI research without telling users when it fired, which McCandlish calls "the wrong choice" [1].

The stated logic is a race that cannot be unwound. The key concept is the "compute multiplier" — an algorithm that lets a model train on fewer chips — and the argument is that such ideas diffuse through papers, leaks and job changes and cannot be recalled once published [1]. Three risks are named: dangerous models spreading, progress outrunning human control, and China closing a US lead McCandlish puts at six to 12 months [1]. The target is concrete: stop models from advancing substantially beyond what Claude Opus 5.5 can already do at AI research [1]. Anthropic has also made targeted training changes since Claude Fable 5.2 — a separate Anthropic model family on which it had already restricted training use — to slow how quickly new models get better at AI R&D [1].

Then the tell. Anthropic says it would "prefer" laws applying to every frontier lab, with waiting periods of perhaps 60–90 days and government power to block a training run or a model release [1]. The two halves are the story: a lab is throttling itself in production today because it cannot bind anyone else, and is asking the state to do the binding.

The response was fast and unusually broad. TechCrunch, which put the question to the critics directly, relays Epic Games CEO Tim Sweeney: the decision is "absolutely not a safety feature and nobody buys claims that it has anything to do with safety" [2]. David Sacks wrote that "the greatest trick Anthropic pulled was defining competition ('racing') as a core safety problem," and biologist Carl T. Bergstrom called the stance "obvious anti-competitive activity" [2]. AI engineer Tejas Kumar's tally of 374 replies across X, Hacker News and Reddit — 291 against, eight for — is relayed by TechCrunch rather than published as a primary source, so treat it as a lead, not a confirmed fact [2]. Bloomberg reports criticism from Nvidia, Elon Musk and open-source advocates [4]; Axios reports Nvidia's Jensen Huang tacitly criticised the restriction [5].

The competitive reading is an inference from Anthropic's own record [1], not a quoted claim, and it is worth stating as one. Restricting which research a customer may run on hardware you rent is a restraint on that customer's work; imposing it while rivals keep selling is a share move. What Anthropic owes is not a defense of racing as a concept but an account of why the instrument is a product policy rather than a statute. Its implicit answer is that statutes are not available on the timeline: the capability being gated arrives whether or not anyone legislates, so the lab ships the gate first and asks for the law afterward.

Watch two things. Whether the next Opus ships with the block on by default [1], and whether the 60–90 day waiting-period ask appears in any actual legislative text. And the structural counterweight: open-weight models — whose parameters anyone can download and run — sit outside any perimeter a single lab can draw for itself, so a gate here relocates research rather than ending it.

## Sources

1. https://www.anthropic.com/news/expanding-safeguards-ai-research
2. https://techcrunch.com/2026-12-19/is-anthropic-restricting-ai-research-for-safety-or-to-kneecap-its-competitors/
3. https://www.reuters.com/business/anthropic-expands-claude-safeguards-block-pretraining-research-2026-12-19/
4. https://www.bloomberg.com/news/articles/2026-12-21/anthropic-s-claude-limits-draws-critics-from-nvidia-musk-open-source
5. https://www.axios.com/2026/12/20/anthropic-claude-research-nvidia-musk-ai
