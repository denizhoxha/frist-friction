---
dispatch: friction 015
tier: paid
status: draft
story_kind: continue
generated: 2026-12-30
---
# The permission layer: the constraint on frontier compute is becoming a license, not a chip

The Export Controls Modernization Act of 2026 passed the Senate by unanimous consent — the chamber's procedure for approving business without a recorded vote — on 20 December, and the House 331–0 on 21 December [1]. It is unsigned. Reuters reported on 24 December, citing NBC News, that the president was set to sign it into law [2].

> Judgment: the signature is the least interesting fact in the story. The bill is the second instrument in a month to regulate the same object, and neither one regulates a chip.

## What the statute writes down

The definition of a controlled chip is two-tiered, and the trigger is processing performance *or* DRAM bandwidth — how fast data can be moved between a chip and its working memory, which is the other half of what makes a chip useful for frontier training, the large clusters used to build the biggest models [7].

> Judgment: an "or" inside a definition is where the loopholes go. A part too slow to trip a performance threshold can still train a large model if it can feed data fast enough; making bandwidth an independent trigger closes that path, and it is the provision that will matter most to anyone sourcing accelerators that were never on the original control list.

The statute separately requires the Bureau of Industry and Security — Commerce's export-control agency, which decides who may send controlled technology abroad — to bring remote access to advanced compute under licensing within 60 days [7]. Remote access means using compute you do not physically hold: a cloud instance, a rented rack, a session inside someone else's hall.

Shipments to China and Macau are pegged, by license condition, to a ratio of the vendor's domestic shipments, and Greenberg Traurig's summary is that the act's reach is not confined to chip companies — it touches all exporters [8].

## The rule that already binds

An interim final rule — a regulation that takes effect immediately, with public comment invited afterwards rather than before — was published on 19 November under the title "Addressing Remote Access to Advanced Semiconductors" [3].

Its Federal Register citation is 91 FR 74970, Volume 91, Number 222 [4]. The signed text is posted in full by GovInfo [5].

Kirkland's analysis is that the rule imposes know-your-customer obligations — the bank-style duty to identify and verify who you are serving — on data centre and cloud operators [6].

> Judgment: read those together and the regulated object has moved twice. The first move is from hardware to access: the November rule reaches a session, not a shipment. The second move is from access to identity: the party carrying the obligation is the operator of the hall and the cloud, a company that designs and fabricates nothing.

## What the two documents add up to

> Judgment: the binding constraint on frontier training compute is no longer whether a chip can be bought or shipped. It is whether a license is issued, and what the applicant must certify about its identity, its parent company, and its effect on American customers. That is a permission layer, and it sits above the supply chain rather than inside it.

The trade framing does not hold the story together. Coverage reported the signing as proceeding despite the China trade track [9], which is the tell: this is running on a domestic legislative timetable that the negotiation with Beijing does not set.

> Judgment: the China-and-Macau ratio condition is a trade instrument wearing an export-control costume. A vendor's permission to serve those markets now scales with what it sells domestically, which rewards the company with the largest home market and penalises the one that built its China business first. Neither outcome is stated in the statute; both follow from pegging one market to another.

## A provenance question worth flagging

The BIS press release for the rule frames the controlled object as "American Super Intelligence Technology" rather than semiconductors, and is indexed with language attributing the rule to the direction of the Department of the Treasury and the National Security Council; that attribution could not be confirmed against the full document, which did not resolve on retrieval [10].

> Judgment: if the attribution is accurate, it changes who you negotiate with. A rule owned by Commerce is a regulatory question with a comment period and an appeal. A rule written at the direction of Treasury and the National Security Council is an interagency national-security decision, and the counterparty is not a regulator but a policy consensus. The agency's own choice of words — intelligence technology, not chips — points the same way.

## What this changes for you

- If you rent compute by the hour, your provider now has a reason to know who you are before you provision, because the duty sits with the operator rather than the buyer [6].
- If you train outside the United States on capacity you do not own, the access path is the regulated thing, not the geography of the hardware [3].
- If you sell into China or Macau, your allowance moves with your domestic volume instead of sitting at a fixed number [8].
- If you make nothing to do with semiconductors, the act still reaches you, because its scope is not limited to chip companies [8].

> Judgment: the agency that must implement the statute is the agency that already wrote the rule. BIS published the November interim final rule and now has 60 days to bring remote access under licensing in statute, so the compliance questions the rule raised will be answered inside the window the bill sets. A deadline is what converts a rulemaking into an obligation.

> Judgment: for anyone building on rented compute, the procurement question has moved ahead of the technical one. "Can I get enough capacity" is now preceded by "who are you, who owns you, and what does this do to American customers" — and the answer to that is a document with a signature on it.

## Sources

1. https://sanctionsnews.bakermckenzie.com/the-export-controls-modernization-act-passes-congress-tighter-ai-chip-controls-chip-security-requirements-and-more/
2. https://www.reuters.com/world/trump-sign-chip-export-controls-into-law-soon-nbc-news-reports-2026-12-24/
3. https://www.federalregister.gov/documents/2026-11-19/2026-23529/addressing-remote-access-to-advanced-semiconductors
4. https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529
5. https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23529.pdf
6. https://www.kirkland.com/publications/kirkland-alert/2026/11/bis-closes-the-remote-access-gap
7. https://www.sidley.com/en/insights/newsupdates/2026/12/congress-passes-new-ai-chip-export-controls-five-key-takeaways
8. https://www.gtlaw.com/en/insights/2026/12/us-congress-passes-sweeping-export-controls-modernization-act-of-2026-targeting-ai-chips-and-compute-but-impacting-all-exporters
9. https://www.yahoo.com/news/politics/articles/trump-sign-chip-export-controls-182450242.html?fr=sycsrp_catchall
10. https://media.bis.gov/sites/default/files/documents/BIS+Issues+Rule+Addressing+Remote+Access+to+American+Super+Intelligence+Technology.pdf
