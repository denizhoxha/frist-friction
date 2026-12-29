---
dispatch: friction 006
tier: free
status: draft
story_kind: new
generated: 2026-12-26
---
# Amazon opened its catalog to an outside agent — and kept the checkout

On December 21, 2026 Amazon announced that Instinct users in the U.S. — Instinct being a third-party personal assistant you message like a contact — can get shopping recommendations from Amazon's store inside iMessage and RCS, the texting apps on iPhone and Android. Users set nothing up and link no Amazon account: they follow a link out of the Instinct conversation into Alexa for Shopping, Amazon's merged shopping assistant, on Amazon's website or app, and complete the purchase while logged into their own Amazon account. Amazon says the experience "works through agent-to-agent conversation and is enabled by Amazon's Shopping Model Context Protocol (MCP)" — MCP being the open standard that lets an AI model reach out and call external tools and data; think of it as a USB port for agents [1].

> Judgment: Amazon adopted the transport and stopped at the door. The outside agent gets recommendations and a hyperlink; the order is placed on Amazon's surface, under Amazon's login, with Amazon's data.

The competing architecture is already written down. The Agentic Commerce Protocol (ACP) is an open, Apache 2.0-licensed standard for programmatic commerce between buyers, AI agents and businesses, under which the business remains merchant of record — the entity legally responsible for the sale — and keeps control over which products can be sold and how orders are fulfilled [2]. ACP defines an "agentic checkout" building block that creates, updates and completes checkout sessions with cart management, and speaks both MCP and REST, the ordinary request-and-response style web services use [3]. OpenAI's implementation spec goes further: with ChatGPT Wallet the customer reviews and approves the purchase inside ChatGPT while the merchant's checkout processes the payment, and Wallet works with existing checkout pages and payment forms with no Wallet-specific integration [4].

> Judgment: set those against Amazon's link-out. Under ACP an agent can hold the cart and hand over a payment credential; under Amazon's design the agent is a referral. Same phrase — "agentic commerce" — two different owners of the order.

That rival standard is not yet a floor anyone can stand on. Instant Checkout in ChatGPT is open only to approved partners, and the ACP specification is maintained by OpenAI and Stripe and is still in beta [5].

> Judgment: a beta spec behind an approved-partner gate is not neutral ground. That vacuum is exactly where Amazon's move lands — Amazon does not have to win a standards fight it declined to join.

Coverage framed this as a first: GeekWire called it Amazon's "first known deal with an outside AI shopping agent" [6]. The partner's framing came from Instinct founder Noah Shinn: "Our job isn't to sell people more things—it's to help them find the right things" [1].

> Judgment: that quote is the tell, not the reassurance. The partner's stated job is finding the right thing; Amazon's structural job is ensuring the right thing gets bought where the account, the ads and the fulfillment already sit.

Alexa for Shopping is consolidation rather than a new bet: Amazon merged Rufus, its in-app shopping assistant, and Alexa+, its consumer AI assistant, into one assistant on the Shopping app and website, announced May 13, 2026 [7]. The category behind it is not speculative — Amazon's AWS engineering blog reported more than 250 million customers used Rufus in 2025, with monthly users up 140% and interactions up 210% year over year [8].

Outward, AWS is selling the same capability to other retailers through its Agentic Shopping Assistant, which gained seven new features in September 2026 [9]. Underneath, the AWS MCP Server reached general availability on May 6, 2026 as a managed server giving AI agents secure, auditable access to AWS services over MCP [10].

> Judgment: Amazon wants to be the infrastructure other people's agents run on, and the merchant of record for its own catalog. Those are one strategy, not two — let agents reach the catalog, never the order.

> Judgment: watch for the moment the hyperlink becomes an API call. If Amazon ever lets an outside agent complete an order instead of pointing at one, the structure has changed; if it doesn't, every "agentic shopping" integration built on this pattern is a referral link with better branding.

## Sources
1. https://www.aboutamazon.com/news/retail/amazon-instinct-alexa-for-shopping
2. https://www.agenticcommerce.dev/
3. https://docs.stripe.com/agentic-commerce/protocols/acp
4. https://developers.openai.com/commerce/specs/checkout
5. https://github.com/agentic-commerce-protocol/agentic-commerce-protocol
6. https://www.geekwire.com/2026/amazon-strikes-ai-shopping-deal-with-instinct-keeps-the-checkout/
7. https://www.aboutamazon.com/news/retail/alexa-for-shopping-ai-assistant
8. https://aws.amazon.com/blogs/machine-learning/how-rufus-scales-conversational-shopping-experiences-to-millions-of-amazon-customers-with-amazon-bedrock/
9. https://aws.amazon.com/blogs/industries/introducing-seven-new-features-of-the-agentic-shopping-assistant-on-aws/
10. https://aws.amazon.com/about-aws/whats-new/2026/05/aws-mcp-server/
