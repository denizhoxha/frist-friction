---
dispatch: friction 016
tier: free
status: draft
story_kind: new
generated: 2026-12-31
---
# A 0.01 F1 gap between open-weight and off-the-shelf models in ontology matching

Ontology matching — deciding which term in one controlled vocabulary means the same thing as which term in another — is the mechanical job underneath every data migration, merger integration and records consolidation. The Ontology Alignment Evaluation Initiative (OAEI) is the annual blind competition in which matching systems are scored against one another on shared test data. Semantic-Agent, an open-source framework for ontology engineering, reports OAEI campaign results in an arXiv preprint posted in October 2025 [1].

The architecture is the reason to read it. Semantic-Agent is not a prompt: it is built as six cooperating language-model agents, each given a slice of the job and a share of the toolset, running over 64 tools exposed through MCP (Model Context Protocol, the standard that lets a language model discover and call outside software), so the model sits inside a workspace rather than being the workspace [2].

The number that matters for buyers is a within-system comparison. On the Digital Humanities track, Semantic-Agent reports a mean F1 of 0.80 using an open-weight model — one whose parameters are published, so anyone can run it without a vendor API — against 0.81 using off-the-shelf models: a gap of 0.01 [2]. F1 is the harmonic mean of precision (of the matches the system returned, how many were right) and recall (of the matches that existed, how many it found), so it penalises both wrong matches and missed ones [2].

Two limits on how far to push this. Semantic-Agent is an arXiv preprint — posted to the public server, not yet through peer review — and the campaign results are the framework's own authors reporting their own entries [1].

> Judgment: the load-bearing number is the shape of the gap, not the decimal — and the shape is narrow. Inside one system, on one track, in one entrant's own unreviewed numbers, the model tier moved the score by 0.01 F1. That is a within-design comparison, not evidence that model choice stops mattering for agent work generally: one task family and one set of self-reported numbers cannot carry a claim that wide. What it does support is narrower and still usable — the open-weight configuration is the same system, so for this workload the on-premises, no-data-egress option is not a downgrade, which is the part a buyer whose documents cannot leave their network can act on now. What to watch: whether an independent OAEI entrant reproduces the gap, and whether the 64-tool surface generalises past ontology matching to the document-and-database work most firms actually buy agents for.

## Sources

1. https://arxiv.org/abs/2510.03318
2. https://semantic-agent.github.io/
