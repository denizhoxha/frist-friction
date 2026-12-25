---
dispatch: friction 005
tier: paid
status: draft
story_kind: new
generated: 2026-12-25
---
# The frontier closes along lines of law and balance sheet, not capability

Three mechanisms decided who can reach the top tier of AI models in the closing weeks of 2026. A statute on export controls cleared the House 331–0 [2]. The European Union's fining powers over general-purpose AI providers became enforceable [8]. Anthropic put its finances on a public schedule for the first time [4]. None of the three concerns what models can do.

Underneath all three, the layer where models actually get used has already moved [3].

## The deployment layer moved first

OpenRouter is a service that routes API requests to whichever model a developer picks [3], and it publishes aggregate analytics from its own platform — a primary record of usage, not a survey.

Open-weight models, meaning models whose files anyone can download and run on their own hardware, handled 78% of routed tokens by 23 November 2026, against 31% in December 2025 [3].

API keys belonging to software agents rather than to humans at a chat window went from 19% of tokens in December 2025 to 79% by November 2026 [3].

Paid tokens grew 52 times between early January and late November 2026 while paid spend grew 8.4 times over the same span [3]. Dividing one by the other puts the average price per token down by roughly a factor of six.

Read together: most production AI traffic in late 2026 is software talking to software [3], running on downloadable weights, at a unit price that fell faster than total spend rose. Money is not the binding constraint for most users. Access is.

## A perimeter drawn around access, not around shipments

S.6088, the Export Controls Modernization Act, passed the House on 21 December 2026 by a vote of 331–0 [2]. The vote is recorded in the Congressional Record for that day, Volume 172 Issue 196, at pages H8119–H8134 [2].

The procedure matters as much as the tally. The bill passed by motion to suspend the rules [2] — a fast track that skips the normal order of business and sharply limits amendments. A unanimous vote taken that way records agreement on the day. It is not a considered policy judgment, and it is not a test of how the bill would hold up over time.

What makes it relevant outside Washington is its target. Export controls have historically attached to goods that physically cross a border. A modernization statute has to answer a different question: whether the regulated act is shipping a machine, or renting time on one. A developer that never moves hardware can still train a model on rented capacity, and a regime that only follows shipments does not reach it. The enrolled text is the operative document and it is public [1].

Anthropic is asking for a perimeter in stronger terms. In a 18 December announcement the company wrote: "We would prefer them not to be [voluntary]: we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60-90 days and government power to block training runs or model releases" [5]. That is not a description of tariffs or hardware restrictions. It is a request for licensing over the acts of training and releasing.

## A fine schedule with a date already on it

The EU AI Act's fining powers over providers of general-purpose AI models — models trained on broad data and reusable across many tasks — apply from 2 August 2026. The ceiling is EUR 15 million or 3% of total worldwide annual turnover, whichever is higher [8]. Turnover means worldwide revenue.

The "whichever is higher" clause is what changes behaviour [8]. Any developer with annual revenue above EUR 500 million clears the euro figure on percentage alone, so the fixed amount is not the constraint; the constraint is a share of global revenue. That turns a classification question — does this release count as a general-purpose AI model under the Act — into a dated financial exposure with a published formula.

The date has passed. The powers are in force now [8], which is why the releases in November and December were made against an enforceable schedule rather than a pending one.

## The balance sheet, and the same split twice

Anthropic filed a Form S-1 with the SEC in October 2026, giving the first detailed public look at its finances [4]. An S-1 is the filing a company makes when it registers securities — usually the first step toward a public listing — and it puts revenue, cost of revenue, and losses into a document anyone can read.

On 18 December the same company announced that starting with its next Opus model it will block research on large-language-model pretraining — the work of building the base model itself, including training data, tokenizers, architectures, optimizers, and scaling methods — at all model sizes, while leaving non-LLM machine learning untouched [5].

A company that has just opened its books is also a company asking regulators for authority to block training runs [5]. What the filing does is make the cost of a research programme visible in public numbers, and visible numbers turn "which tier do we release" from a research preference into a financial position.

The same split shows up in two unrelated labs inside one month. Alibaba released Qwen4-Max on 16 November 2026 — 2.4 trillion parameters, one-million-token context — sold only through a paid API; only the smaller Qwen4 models received open weights, with Qwen4-35B-A3B published on Hugging Face on 4 December [6]. Parameters are the adjustable values inside a network and the rough proxy for model size; the context window is how much text the model can hold at once. Mistral released open-weight previews of Mistral 5 Flash (422 billion total parameters, 24 billion active) and Mistral 5 Nano (95 billion total, 7 billion active) on 17 December, positioned explicitly against Chinese open-weight models [7]. "Active" parameters are the subset that does work on each token, which is why a 422-billion-parameter model that activates 24 billion can be run cheaply.

One lab keeps its largest model behind a paid API and opens the tiers below it [6]. The other opens two smaller models and holds the top. What both announcements describe is placement: which tier is open, which is rented.

## The ceiling

Open weights already carry the majority of routed tokens [3], and the majority of that traffic is software-to-software [3]. The legal perimeter is being argued over as control of training and release rather than control of shipments [5]. The fine schedule is dated and enforceable [8]. The disclosure that makes withholding a priced decision is now public [4].

For everyone outside the perimeter — developers who cannot get a frontier lab's approval [5], and users whose traffic never touches a paid API — the effective ceiling is the open tier. The question to ask about any new model is therefore not how good it is. It is which side of the line it was released on, and who drew that line.

## Sources

1. https://www.congress.gov/119/bills/s6088/BILLS-119s6088enr.pdf
2. https://www.govinfo.gov/content/pkg/CREC-2026-12-21/html/CREC-2026-12-21-pt1-PgH8119.htm
3. https://openrouter.ai/data/newsletter/state-of-ai-2026
4. https://www.sec.gov/Archives/edgar/data/2130357/000162828026067168/0001628280-26-067168-index.html
5. https://www.anthropic.com/news/expanding-safeguards-ai-research
6. https://www.alibabagroup.com/en-US/document-2060139246777270272
7. https://mistral.ai/news/mistral-5/
8. https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-101

