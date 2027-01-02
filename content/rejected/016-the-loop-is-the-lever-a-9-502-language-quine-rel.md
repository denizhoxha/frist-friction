---
dispatch: friction 016
tier: free
status: draft
story_kind: new
generated: 2026-12-31
---
# The check is the constraint: a 9,502-hop relay, and the harness lesson it makes concrete

A quine is a program whose entire output is its own source code [3].

Geoffrey Huntley wrote a relay version: the same program re-expressed in a different language at each of 9,502 hops, each language emitting the source of the next, with the list of languages itself carried as the payload — and every handoff checked byte-exactly, meaning character for character, so that what one language prints must equal what the next expects or the run halts at that hop [1].

The chain runs in offline WebAssembly sandboxes — WebAssembly is a compiled-code format that browsers execute inside a sealed container, and "offline" here means no network access anywhere in the pipeline [2].

> Judgment: read this as an analogy, not as an experiment on agents. There is no model in the loop — it is a fixed chain of programs, same input, same output, every time — so it cannot tell you anything about drift or about what ends a long automated run. What it does make concrete is the shape of a check. Because every hop has exactly one correct output, the question "did the step work?" collapses into a byte comparison that takes milliseconds and can be run 9,502 times in a row, and the run stops at the first mismatch rather than continuing into a wrong answer. That is the property most long automated runs lack, and it is expensive to build.

The lab-side counterpart is Anthropic's research page on effective harnesses for long-running agents, which takes the harness as its subject. A harness is the scaffolding wrapped around a model: the tools it can call, the state it carries between steps, the checks it runs before declaring work done [4].

The two artifacts are not the same document, and the difference is the useful part. The harness page is prescriptive — it is about how to build the wrapping, and it stops at the boundary of your own system. The relay is a mechanism you can watch operate one handoff at a time, and the place it breaks is exactly the hop where the bytes stopped matching [1].

Huntley's loop practice goes by the name Ralph: run a coding agent repeatedly against a goal it can check for itself, instead of issuing one long prompt and hoping [5]. The pattern has left the hobbyist corner — Claude's own resource library now carries a primer on getting started with loops, meaning setting an agent up to work in repeated cycles rather than single turns [6].

> Judgment: the transferable move is unglamorous. Before you lengthen an agent run, write the check that says it worked — a test suite, a byte comparison, a schema validator, a type checker, a build that compiles or doesn't. If you cannot write that check, the loop will drift and no amount of model breadth will notice. The sealed sandbox is the other half and the detail practitioners skip: a check that can reach the network can be satisfied by the network; a check that runs sealed can only be satisfied by the work. So the question to put to an agent vendor is not which model it uses but what verification it ships with — and the relay earns your attention because it shows what an exact check looks like when it is the whole design, which is a much shorter list of things than most harnesses contain.

## Sources

1. https://ghuntley.com/quine/
2. https://github.com/ghuntley/blood-ouroboros
3. https://en.wikipedia.org/wiki/Quine_(computing)
4. https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
5. https://ralphloop.sh/blog/who-invented-the-ralph-technique/
6. https://claude.com/resources/articles/getting-started-with-loops
