# Sources registry

Every source used in any dispatch, with its fetch record. This is the audit
trail behind the grounding rule: no claim exists in a published dispatch
without a row here.

Generated: 2026-12-24 · 11 sources

| # | Title | URL | Kind | Fetched | Used in |
|---|---|---|---|---|---|
| 1 | Can Your Agent's Memory Find the Answer? Introducing recall-eval | <https://huggingface.co/blog/recall-eval> | web fetch | 2026-12-23 | Dispatch #001 |
| 2 | The Agent Said It Was Done. The Database Disagreed. | <https://huggingface.co/blog/microsoft/thinkingbox> | web fetch | 2026-12-23 | Dispatch #001 |
| 3 | How to build and maintain an agentic evaluation | <https://huggingface.co/blog/agentic-evals> | web fetch | 2026-12-23 | Dispatch #001 |
| 4 | The finest Qwen4 harness adapters | <https://huggingface.co/blog/qwen4-harness-adapters> | web fetch | 2026-12-23 | Dispatch #001 |
| 5 | OpenAI and Salesforce expand partnership | <https://openai.com/index/expanding-our-salesforce-partnership> | web fetch | 2026-12-23 | Dispatch #002 |
| 6 | OpenAI and AWS expand partnership at re:Invent | <https://openai.com/index/openai-aws-reinvent-2026> | web fetch | 2026-12-23 | Dispatch #002 |
| 7 | Introducing OpenAI for Chile | <https://openai.com/index/introducing-openai-for-chile> | web fetch | 2026-12-23 | Dispatch #002 |
| 8 | ChatGPT Enterprise now available in AWS Marketplace | <https://openai.com/index/chatgpt-enterprise-aws-marketplace> | web fetch | 2026-12-23 | Dispatch #002 |
| 9 | Agentic systems paper (arXiv 2506.07982) | <https://arxiv.org/abs/2506.07982> | web fetch (auto-draft) | 2026-12-24 | 001-agents |
| 10 | Surprising agent behavior in EIM1 (OpenAI) | <https://openai.com/index/surprising-agent-behavior-in-eim1> | web fetch (auto-draft) | 2026-12-24 | 001-agents |
| 11 | Gmail newsletter item (message 1a2a6c0f…) | <gws:message-id:1a2a6c0f7a0476bb> | email (allowlisted) | 2026-12-24 | 001-agents |

## How to verify any row

1. Open the URL — it must exist and match the title.
2. `data/fetched-sources.json` holds the raw fetched text for web rows.
3. Email rows: `gws gmail +read --id <message-id>` with an allowlisted sender.
4. `pipeline/verify_draft.py` mechanically enforces that every draft
   paragraph cites one of these.

## Policy

- Web rows: public feeds/pages only, fetched this session or recorded here.
- Email rows: allowlisted public newsletters only; never private mail.
- Claims may not exceed what the fetched text supports; interpretation is
  blockquoted and labeled as opinion.