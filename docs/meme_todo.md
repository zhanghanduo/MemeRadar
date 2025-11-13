 # Meme Radar Development TODO

> Goal: Extend TrendRadar into MemeRadar by introducing dedicated meme ingestion and MCP tooling for Chinese and English ecosystems.

---

## 0. Baseline Preparation
- [ ] Confirm final requirements & acceptance criteria with stakeholders.
- [ ] Inventory current config / output conventions; decide how meme data coexists with news data.
- [ ] Define unified meme schema (`title`, `slug`, `summary`, `origin`, `first_seen`, `tags`, `language`, `media`, `source_type`, `metrics`).
- [ ] Decide storage layout (`output/memes/<lang>/<date>/txt`) and whether existing `ParserService` can be parameterized vs. duplicating logic.
- [ ] Allocate API credentials (DailyHotAPI, KnowYourMeme, Reddit, etc.) and document rate limits.

---

## 1. Repo & Config Foundation
1. Create `meme_ingestor/` package with shared helpers (HTTP client, normalization, persistence).
2. Extend `config/config.yaml`:
   - [ ] Add `data_domains: { news: ..., memes: ... }`.
   - [ ] For each meme source define:
     ```yaml
     meme_sources:
       - id: happy_dict
         language: zh
         type: glossary
         endpoint: ...
         auth:
           api_key: ${HAPPY_DICT_KEY}
         schedule: hourly
         enabled: true
     ```
   - [ ] Introduce `meme_output_root` & `meme_keywords_file`.
3. Split keyword files:
   - [ ] Keep `config/frequency_words.txt` for news.
   - [ ] Add `config/meme_keywords.txt` (流行语/梗同义词) + `config/meme_tags_en.txt`.
4. Update `validators.get_supported_platforms` (or sibling helper) to load meme sources when relevant.
5. Update documentation (`readme.md`, `agents.md`) describing the new domain separation.

Deliverable: Config + doc changes merged, no runtime logic yet.

---

## 2. Chinese Meme Pipeline (`zh`)

### 2.1 Data Fetchers
- [x] Implement `HappyDictFetcher` (HTML/API parser).
- [x] Implement `MoyuDictFetcher`, `YouGengFetcher`, etc. behind common interface (`BaseMemeSource`).
- [x] Implement `DailyHotApiFetcher` tailored for "热梗榜" endpoints.
- [x] Add throttling/retry/backoff shared helper.

### 2.2 Normalization & Storage
- [x] Map heterogeneous fields to schema (title, alias, definition, origin event, usage examples, media url, metrics).
- [x] Generate `slug` (pinyin slugify) + `tags`.
- [x] Persist to `output/memes/zh/YYYY年MM月DD日/txt/<source>-<timestamp>.txt`.
- [x] Update / extend `ParserService` to read meme txt format (maybe `ParserService.read_all_memes_for_date(domain='memes', language='zh')`).
- [x] LLM-assisted dedup module merges重复梗（可选 OpenAI 配置）。
- [ ] Cache results (reuse `CacheService`).

### 2.3 Scheduling
- [ ] Option A: integrate into `main.py` via new `MODE=meme`.
- [x] Option B: add `meme_ingestor/main.py` triggered by cron/Docker Compose.

Deliverable: Running command populates local meme output for CN sources.

---

## 3. English Meme Pipeline (`en`)

### 3.1 Data Fetchers
- [ ] `KnowYourMemeFetcher` (web/APIs, respect robots, use caching).
- [ ] `RedditMemeFetcher` (Reddit API or reddit-memes-api wrapper) with subreddit list & sort options.
- [ ] `ImgflipFetcher` for template metadata & usage stats.
- [ ] Optional: `UrbanDictionaryFetcher` for slang entries tagged as memes.

### 3.2 Normalization
- [ ] Extend schema with `language: en`, `nsfw`, `popularity_score`, `media_type`.
- [ ] Handle UTC timestamps; convert to local display.
- [ ] Persist under `output/memes/en/YYYY-MM-DD/txt`.

### 3.3 Compliance & Caching
- [ ] Implement API key loading from env/config.
- [ ] Rate limit wrappers (Reddit 60 req/min, KYM courtesy delays).
- [ ] Media storage strategy (download vs. reference URL).

Deliverable: Command populates English meme dataset.

---

## 4. MCP Layer Enhancements

### 4.1 Services
- [ ] Create `MemeDataService` (mirror of `DataService` but pointing at meme output & keyword files).
- [ ] Extend `ParserService` with `domain` parameter and specialized parser if needed.
- [ ] Add `MemeAnalyticsService` for meme-specific KPIs.

### 4.2 Tools
1. `mcp_server/tools/meme_cn.py`
   - [ ] `get_latest_cn_memes(platforms, limit)`
   - [ ] `search_cn_memes(keyword, date_range, tags)`
   - [ ] `analyze_cn_meme_trend(topic, date_range)`
2. `mcp_server/tools/meme_en.py`
   - [ ] `get_latest_en_memes(subreddits/templates, limit)`
   - [ ] `search_en_memes(keyword, sort_by, date_range)`
   - [ ] `analyze_en_meme_diffusion(meme_id, channels)`
3. register tools in `server.py` with clear descriptions explaining culture/usage context.

### 4.3 Shared Utilities
- [ ] Keyword matching: use dedicated `meme_keywords` per language.
- [ ] Similarity scoring tuned for memes (Levenshtein + alias list).
- [ ] Sentiment/tonality classification (e.g., wholesome / dark / absurd).

Deliverable: MCP exposes separate toolsets for CN & EN meme workflows.

---

## 5. Reporting & Push
- [ ] Create `templates/meme_digest_zh.md` / `_en.md`.
- [ ] Extend notification pipeline to support `meme_digest` push (Feishu, email).
- [ ] Add CLI flags/env to choose `NEWS`, `MEME_CN`, `MEME_EN`, or combos.
- [ ] Provide sample output (screenshots via `index.html` variant).

---

## 6. Testing & QA
- [ ] Unit tests for fetchers (use recorded fixtures).
- [ ] Parser tests for new txt format.
- [ ] Integration tests for MCP tools (invoke via FastMCP test harness).
- [ ] Load test for high-volume meme ingestion.
- [ ] Monitoring hooks (logs, metrics) added to Docker compose.

---

## 7. Rollout Checklist
- [ ] Update `readme.md` with MemeRadar instructions.
- [ ] Document environment variables & API keys.
- [ ] Provide migration guide for existing users (how to enable/disable memes).
- [ ] Version bump + changelog entry.
- [ ] Announce release & collect feedback.

---

## Execution Strategy
1. Finish Section 1 deliverables → open PR.
2. Implement Section 2 (Chinese pipeline) → merge.
3. Implement Section 3 (English pipeline) → merge.
4. Layer on Section 4 (MCP tools) using new services.
5. Roll Section 5-7 to polish release.

Each phase should ship independently so users can adopt gradually (feature flags in config).
