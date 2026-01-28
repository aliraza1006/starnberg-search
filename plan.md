# Plan: Integrate Apify LinkedIn scraping into collector

## Goal
Extend the collector so that, in addition to web search, it also pulls recent LinkedIn posts from competitor LinkedIn pages (last N days) and feeds them through the existing relevance evaluation pipeline.

## Scope decision (v1)
- Start from a known competitor list (e.g. the `workpath` competitor list we already maintain).
- For each competitor name, discover the official LinkedIn profile/company URL via Tavily.
- Cache the resolved LinkedIn URL(s) per tenant.
- Use Apify with `urls=[...]` to scrape recent posts.
- Do not do “competitor discovery” (finding new competitor names) in v1.
- Strict mode: only accept LinkedIn company URLs matching `https://www.linkedin.com/company/...` (or equivalent `linkedin.com/company/...`). If no company URL is found, mark the competitor as unresolved and skip LinkedIn scraping for that competitor.

## Constraints / assumptions
- We will use Apify Actor: `Wpp1BZ6yGWjySadk3` (as provided).
- Authentication will be via `APIFY_TOKEN` in environment variables (never hardcode).
- “Last few days” will be controlled by existing `COLLECTOR_NUMBER_OF_DAYS_BACK` (or a new dedicated env var if needed).
- We will normalize LinkedIn posts into the same internal structure used for web search results so downstream components (source filtering, relevance evaluator, deduping) can be reused.

## Actor input fields we will use (from README)
- **`urls` (required)**
  - Type: array (1..1500)
  - Supported: LinkedIn post search URL, LinkedIn user or company profile URL, LinkedIn post URL
- **`limitPerSource` (optional)**
  - Type: integer (>= 1)
  - We will map from a config value like `LINKEDIN_MAX_POSTS_PER_SOURCE`.
- **`scrapeUntil` (optional)**
  - Type: string (date)
  - We will set this to "now - COLLECTOR_NUMBER_OF_DAYS_BACK" so we only keep posts newer than the cutoff.
- **`deepScrape` (optional, default true)**
  - Type: boolean
  - We will default to true, but allow overriding via `LINKEDIN_DEEP_SCRAPE`.
- **`rawData` (optional, default false)**
  - Type: boolean
  - We will keep false in normal runs; enable only for debugging schema mismatches.

## Milestones

### 1) Understand the Actor I/O contract (Apify)
- Confirm the actor’s input schema (expected fields) and output dataset item schema.
- Confirm required `urls` format(s) we will support in v1:
  - company page URLs (preferred)
  - optionally explicit post URLs
  - optionally LinkedIn search URLs (if we decide to support keyword-based searches)
- Identify supported filters:
  - company/page URLs vs keyword searches
  - date range / recency controls
  - maximum items per page / run
- Decide whether we run:
  - async run + poll dataset items, or
  - sync run endpoint (if supported) for simpler execution.

### 2) Add a LinkedIn source layer to the collector
- Introduce a new abstraction (recommended): `LinkedInPostClient` (or similar) that returns normalized “search results”.
- Keep existing Tavily search intact; merge results from both sources.
- Ensure per-tenant configuration for competitor names exists (already present for `workpath`).
- Add LinkedIn URL resolution via Tavily + caching:
  - input: competitor name
  - output: LinkedIn company/profile URL
  - persist mapping per tenant to avoid re-resolving every run

### 3) Implement Apify client wrapper
- Add an Apify client module that:
  - reads `APIFY_TOKEN`
  - starts the actor run with the proper input
  - waits for completion
  - pulls dataset items
  - maps items to internal records
- Normalization mapping should produce:
  - **url** (LinkedIn post URL)
  - **title** (if available) or short synthetic title
  - **content/snippet** (post text)
  - **published_at** (timestamp)
  - **source** identifier (e.g. `linkedin/apify`)

### 4) Wire into existing pipeline
- Where to integrate:
  - either extend the existing `SearchClient` to be a “multi-source” client, or
  - update `CollectorImpl` / `AgenticCollector` to query both Tavily and LinkedIn client(s).
- Reuse existing relevance evaluation logic:
  - feed LinkedIn results into the same `RelevanceEvaluator.evaluate(...)`
- Deduplication:
  - use canonical URL (post URL) to avoid duplicates across sources.

### 5) Configuration + tenant scoping
- Add environment variables:
  - `APIFY_TOKEN` (required)
  - optionally `APIFY_ACTOR_ID` (default `Wpp1BZ6yGWjySadk3`)
  - optionally `LINKEDIN_MAX_POSTS_PER_SOURCE` (maps to actor `limitPerSource`)
  - optionally `LINKEDIN_DEEP_SCRAPE` (maps to actor `deepScrape`)
- Add a tenant-scoped competitor LinkedIn config (v1):
  - in DI: for tenant `workpath`, set a list of LinkedIn page URLs/handles for the competitor list.
- Later (v2): move this to a proper tenant config file / YAML.

### 6) Testing & validation
- Unit tests:
  - mapping of Apify dataset items -> normalized internal result
  - filtering by date window (last N days)
  - merge + dedupe behavior
- Integration test (optional, gated):
  - only run when `APIFY_TOKEN` is present
  - verify we can fetch at least 1 item and pass it through relevance evaluation

## Open questions
- Do we already have (or want) competitor LinkedIn URLs for the competitor list, or should we resolve them programmatically?
- Should LinkedIn posts be treated as a higher-priority source vs normal web search results?
- Is “last few days” strictly based on post timestamp, or also allow “last interaction/reshare”? 

## Implementation checklist (high-level)
- Add Apify wrapper module
- Add LinkedIn post client abstraction
- Add normalization mapping
- Merge into collector
- Add DI wiring + env config
- Add tests
