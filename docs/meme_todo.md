 # Meme Radar Development TODO

> Goal: Extend TrendRadar into MemeRadar by introducing dedicated meme ingestion and MCP tooling for Chinese and English ecosystems.

---

## 0. Baseline Preparation
- [ ] Confirm final requirements & acceptance criteria with stakeholders.
- [ ] Inventory current config / output conventions; decide how meme data coexists with news data.
- [ ] Define unified meme schema (`title`, `slug`, `summary`, `origin`, `first_seen`, `tags`, `language`, `media`, `source_type`, `metrics`).
- [ ] Decide storage layout (`output/memes/<lang>/<date>/txt`) and whether existing `ParserService` can be parameterized vs. duplicating logic.
- [ ] Allocate API credentials (DailyHotAPI, KnowYourMeme, Reddit, etc.) and document rate limits.
- [x] Provide `.env` example to consolidate OPENAI/Reddit/Feishu/Email secrets。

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
- [x] `KnowYourMemeFetcher` (web/APIs, respect robots, use caching).
- [x] `RedditMemeFetcher` (Reddit API or reddit-memes-api wrapper) with subreddit list & sort options.
- [x] `ImgflipFetcher` for template metadata & usage stats.
- [x] Optional: `UrbanDictionaryFetcher` for slang entries tagged as memes.

### 3.2 Normalization
- [x] Extend schema with `language: en`, `nsfw`, `popularity_score`, `media_type`.
- [x] Handle UTC timestamps; convert to local display.
- [x] Persist under `output/memes/en/YYYY-MM-DD/txt`.

### 3.3 Compliance & Caching
- [x] Implement API key loading from env/config.
- [x] Rate limit wrappers (Reddit 60 req/min, KYM courtesy delays).
- [x] Media storage strategy (download vs. reference URL).

Deliverable: Command populates English meme dataset.

---

## 4. MCP Layer Enhancements

### 4.1 Services
- [x] Create `MemeDataService` (mirror of `DataService` but pointing at meme output & keyword files).
- [x] Extend `ParserService` with `domain`参数/缓存（`read_meme_records_for_date`）。
- [x] Add `MemeAnalyticsService` for meme-specific KPIs（时序统计、Top榜）。

### 4.2 Tools
1. `mcp_server/tools/meme_cn.py`
   - [x] `get_latest_cn_memes(platforms, limit)`
   - [x] `search_cn_memes(keyword, date_range, tags)`
   - [x] `analyze_cn_meme_trend(topic, date_range)`
2. `mcp_server/tools/meme_en.py`
   - [x] `get_latest_en_memes(subreddits/templates, limit)`
   - [x] `search_en_memes(keyword, sort_by, date_range)`
   - [x] `analyze_en_meme_diffusion(meme_id, channels)` *(实现为趋势分析接口)*
3. [x] register tools in `server.py` with clear descriptions explaining culture/usage context.

### 4.3 Shared Utilities
- [x] Keyword matching: use dedicated `meme_keywords` per language.
- [x] Similarity scoring/去重：slug 归一化 + LLM merge (`deduplicator.py`)。
- [x] Sentiment/tonality classification (e.g., wholesome / dark / absurd)。

Deliverable: MCP exposes separate toolsets for CN & EN meme workflows.

---

## 5. Reporting & Push
- [x] Create `templates/meme_digest_zh.md` / `_en.md`.
- [x] Extend notification pipeline to support `meme_digest` push (Feishu, email) via `meme_ingestor/digest_cli.py --notify`.
- [x] Add CLI flags/env to choose `MEME_CN` / `MEME_EN` / both (`--languages zh en`, `.env` template provided).
- [x] Provide sample output (`reports/sample_meme_digest.*.md`).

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
