# Sources registry — a registry of PLACES

This file is NOT an article ledger. It is the registry of index pages the
pipeline browses every cycle — "what's going on at OpenAI, what's going on at
Anthropic" — so the collector never waits on a feed going quiet. Per-article
receipts do NOT live here anymore: they live in `data/fetched-sources.json`
(raw fetched text) and the `signals` table in `data/pipeline.db` (every
harvested item, its source, tier, and pool membership).

Method values:

- `rss` — working feed; the collector parses it directly.
- `page` — plain HTTP + HTML parse; no browser needed.
- `browser` — bot-blocked; needs a real browser (Deniz can log in). The
  pipeline skips these rows for unattended harvest.

## Index pages

Last verified: 2026-12-27 (do not re-guess URLs; re-verify before changing).

| Site | Index URL | Method | Last verified |
|---|---|---|---|
| OpenAI News | https://openai.com/news/rss.xml | rss | 2026-12-27 |
| Anthropic News | https://www.anthropic.com/news | page | 2026-12-27 |
| Google DeepMind | https://deepmind.google/blog/rss.xml | rss | 2026-12-27 |
| Google AI Blog | https://blog.google/innovation-and-ai/technology/ai/rss/ | rss | 2026-12-27 |
| Hugging Face Blog | https://huggingface.co/blog/feed.xml | rss | 2026-12-27 |
| Mistral AI News | https://mistral.ai/news | page | 2026-12-27 |
| Meta AI Blog | https://ai.meta.com/blog/ | page | 2026-12-27 |
| Figure | https://www.figure.ai/news | page | 2026-12-27 |
| Thinking Machines | https://thinkingmachines.ai/news/ | page | 2026-12-27 |
| Epoch AI | https://epoch.ai/blog | page | 2026-12-27 |
| AAIF News | https://aaif.io/news | page | 2026-12-29 |
| AGNTCY Blog | https://blogs.agntcy.org/feed.xml | rss | 2026-12-29 |
| BBC World | https://feeds.bbci.co.uk/news/world/rss.xml | rss | 2026-12-29 |
| Al Jazeera | https://www.aljazeera.com/xml/rss/all.xml | rss | 2026-12-29 |
| France24 | https://www.france24.com/en/rss | rss | 2026-12-29 |
| DW World | https://rss.dw.com/xml/rss-en-world | rss | 2026-12-29 |
| Simon Willison | https://simonwillison.net/ | page | 2026-12-27 |
| Geoffrey Huntley | https://ghuntley.com/rss/ | rss | 2026-12-31 |
| Google News: AI | https://news.google.com/rss/search?q=AI+model+OR+LLM+OR+"open+weights"+when:48h | rss | 2026-12-31 |
| Google News: AI regulation | https://news.google.com/rss/search?q="AI+regulation"+OR+"AI+act"+OR+"AI+policy"+when:48h | rss | 2026-12-31 |
| Google News: chips & export | https://news.google.com/rss/search?q="export+control"+OR+"chip+supply"+OR+semiconductor+when:48h | rss | 2026-12-31 |
| x.ai News | https://x.ai/news (redirects to https://spcxai.com/news) | browser | 2026-12-27 |
| Z.ai / GLM | https://z.ai/blog | browser | 2026-12-27 |

## Parser notes (verified 2026-12-27)

- **OpenAI News** — rss feed carries 1492 items. The page
  https://openai.com/news/ also parses (aria-label
  `Title - Category - Date` + `href=/index/...`) as a fallback path.
- **Anthropic News** — rows are `<li class="bxgyUW_row">` containing
  `<time>DATE</time>` + `<a href="/news/slug"><h3>TITLE</h3></a>`; exclude
  category slugs `announcements/features/safeguards/security/partnerships/
  policy/product`.
- **Google DeepMind** — rss, 100 items; the feed is gzip-only, so fetchers
  must send `Accept-Encoding: gzip` and decode.
- **Google AI Blog** — rss, 20 items.
- **Hugging Face Blog** — rss feed works; https://huggingface.co/blog
  page-parse also available.
- **Mistral AI News** — links `/news/slug/` with inline `Month D, YYYY`
  dates inside the same anchor block (trailing date, then `By <author>`);
  skip `/news/rss` and search-suggestion anchors.
- **Meta AI Blog** — WEAK: featured posts only; the RSS path
  (https://ai.meta.com/blog/rss/) returns an HTML error page, and plain
  fetches of the blog index are bot-blocked from this machine. Marked as
  such; a failed/empty parse must never kill the cycle.
- **Figure** — links `/news/slug` with dates `Month D, YYYY` (date FIRST in
  the anchor text, then the title).
- **Thinking Machines** — links `/news/slug/` with inline `Mon D, YYYY`
  dates (date LAST in the anchor text).
- **Epoch AI** — posts live at `/data-insights/...` with ISO dates; the
  blog page embeds the post list as JSON (url/title/date/description),
  which the collector parses.
- **AAIF News** (Agentic AI Foundation, aaif.io) — the /news page embeds its
  post list as escaped JSON in a Next.js flight script: entryType,
  publishedAt, redirectLink, slug, summary, and a thumbnail object whose
  title is the human headline. The visible anchors are image cards with no
  text, so the collector parses the embedded JSON (`aaif_page` parser).
  Items with a redirectLink (press coverage) point at the outlet, not aaif.io.
  Verified 2026-12-29: 14 unique items.
- **AGNTCY Blog** — the project's own technical blog (blogs.agntcy.org,
  Linux Foundation) has a working Atom feed at /feed.xml (22 entries,
  verified 2026-12-29); harvested as rss. The agntcy.org/articles page is a
  community aggregator with external resourceLinks — discovery only, the
  feed is the primary index.
- **World-news wires** (BBC World, Al Jazeera, France24, DW World) — added
  2026-12-29 for BREADTH: the paid Correlations tier must sweep today's
  world news (wars, sanctions, chip exports, energy) as cross-domain raw
  material, not just AI-lab signal. All four serve plain HTTP RSS/Atom
  (verified: 24/25/24/11 items); Guardian 403s and is excluded. They are
  tier-2 but hard-capped at 8 pool items (WORLD_CAP) so they can never
  crowd out AI signal, and the free tier treats them as correlation seeds
  only — never dispatch material under the lab-owned rule.
- **Simon Willison** — https://simonwillison.net/atom/everything/ also
  works and is what the collector harvests (same site, stable feed).
- **x.ai News** — curl gets 403; Chrome renders "Latest updates" with dated
  posts + a Grok timeline; no login needed. Browser-only row.
- **Z.ai / GLM** — JS-only page; fallback for releases is
  github.com/zai-org. Browser-only row.

## Provenance rule

Newsletters are **leads only, never receipts** — they tell us which stories
exist; a dispatch may only cite a **primary source** (the vendor/lab's own
page) or **original reporting** (the outlet that broke it). A signal surfaced
by a newsletter must be resolved to its primary source before any draft cites
it. Before a draft cites anything, fetch the URL and store the text in
`data/fetched-sources.json`; `pipeline/verify_draft.py` enforces the gate.

## Reporting outlets

Where the newsletters find reporting-side stories (original reporting only —
never aggregator rewrites):

- TechCrunch
- The Decoder
- GBHackers
- SiliconANGLE

## Newsletter leads (discovery only)

These tell us which stories exist. Nothing here is ever cited as a source.

- AlphaSignal
- OpenTools (opentools.ai/newsroom)
- AI Breakfast
- Evolving AI
- TAAFT
- Humai
- Pragmatic Engineer
- FutureTools