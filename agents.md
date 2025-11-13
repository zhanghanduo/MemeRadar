# MemeRadar / TrendRadar Agents Guide

为方便 AI Agent 快速掌握代码库，本文件聚焦「结构、职责、依赖、扩展方式」。配合 `readme.md` 可形成完整的产品/技术上下文。

---

## 1. 项目速览
- **项目定位**：聚合 10+ 平台热点（NewsNow API 数据），支持关键词筛选、权重排序、多渠道推送，并通过 **FastMCP 2.0** 暴露工具给 AI 客户端。
- **双入口**：
  1. `main.py` —— 定时爬虫 + 推送（CLI / Docker / GitHub Actions）。
  2. `mcp_server/server.py` —— Agent 友好的工具服务器（stdio / HTTP）。
- **核心资产**：`config/`（运行配置与关注词）、`output/`（日期分区 txt 数据）、`mcp_server/`（MCP 相关代码）。

---

## 2. 目录地图（常用部分）

| 路径 | 说明 |
| --- | --- |
| `main.py` | 传统模式：加载配置 → 调用 NewsNow API → 写入 `output/` → 生成报告/推送。 |
| `mcp_server/` | FastMCP 应用，含工具层(`tools`)、服务层(`services`)、公共工具(`utils`)。 |
| `meme_ingestor/` | 新的梗数据抓取/归一化脚手架（中英文源共享基础设施）。 |
| `config/config.yaml` | 全局配置（爬虫、推送、权重、平台等）。 |
| `config/frequency_words.txt` | 关注词清单：`普通词,必须词+,过滤词!` 语法。 |
| `config/meme_keywords.txt` / `config/meme_tags_en.txt` | 中英文梗关键词/标签的独立词表。 |
| `meme_ingestor/deduplicator.py` | 依赖 LLM 的梗数据去重合并工具。 |
| `templates/` | `meme_digest_zh.md` / `_en.md` 模板文件。 |
| `reports/` | 生成的梗日报样例与输出目录。 |
| `env.example` | 环境变量示例，复制为 `.env` 并填入密钥。 |
| `output/<日期>/txt/*.txt` | 爬虫产出（Git 忽略，运行时生成），`ParserService` 读取。 |
| `index.html` | 热点报告模板（供本地预览/截图分享）。 |
| `docker/` | Docker 镜像 + `supercronic` 任务管理脚本。 |
| `README-*.md` | 主 README、Cherry Studio / MCP FAQ 指南。 |
| `docs/meme_todo.md` | MemeRadar 分阶段开发计划/TODO。 |
| `setup-*.sh|bat`, `start-http.*` | 一键安装 & 运行脚本。 |

---

## 3. 数据与执行流

### 3.1 爬虫 & 推送（`main.py`）
1. **加载配置**：`load_config()` 汇总 `config.yaml` + 环境变量（推送密钥优先取 env）。  
2. **数据抓取**：针对配置的 `platforms` 调用 `https://newsnow.busiyi.world/api/s?id=<platform>&latest`（支持代理与重试）。  
3. **持久化**：写入 `output/YYYY年MM月DD日/txt/<timestamp>.txt`，文件内按 `platform_id | name` + 排名行格式存储。  
4. **数据处理**：计算权重（60% 排名 + 30% 频次 + 10% 热度）、关键词过滤、生成 HTML/Markdown 报告。  
5. **推送**：飞书/钉钉/企微/Telegram/邮件/ntfy，多渠道批量发送并支持推送时间窗口。  

### 3.2 MCP 工具调用
1. 客户端（如 Cherry Studio）通过 stdio/HTTP 调用 `mcp_server/server.py:run_server()` 注册的工具。  
2. `server.py` 使用单例 `_get_tools()` 初始化 `DataQueryTools / AnalyticsTools / ...`。  
3. 工具层校验参数（`utils/validators.py`），再调用服务层（`services/data_service.py` 等）。  
4. 服务层通过 `ParserService` 解析 `output/`、`config/`、`frequency_words.txt`，并用 `CacheService` 做 15~60 分钟 TTL 缓存。  
5. 结果转成 JSON（`json.dumps(..., ensure_ascii=False, indent=2)`）返回给 Agent。  

---

## 4. 配置 & 静态数据

### 4.0 数据域拆分
- `data_domains.news`: 延续传统新闻数据（output 根目录 + `frequency_words.txt`）。
- `data_domains.memes`: 新增梗域，定义独立的 output 根目录、默认语言、英文标签文件等，便于运行期在新闻/梗之间快速切换。
- `meme_ingestor` 段：集中控制拉取间隔、默认启用的源列表，以及 LLM 去重开关。

### 4.1 `config/config.yaml`
- `app`: 远程版本检查。  
- `crawler`: 请求间隔、代理与开关。  
- `meme_sources`: 梗数据源宣告（`id/language/type/endpoint/auth/schedule/params`）。  
- `report`: `mode`（daily/current/incremental）、`rank_threshold`。  
- `notification`: 批量尺寸、推送窗口、Webhook/邮箱/ntfy。  
- `weight`: `rank/frequency/hotness` 三权重（需相加≈1）。  
- `platforms`: 平台 `id` & `name` 列表（MCP 工具默认按此过滤）。  

### 4.2 `config/frequency_words.txt`
- 每行一个词组，`普通词`、`必须词+`、`过滤词!` 组合。  
- `ParserService.parse_frequency_words()` 解析为 `{required, normal, filter_words}`，供 `DataService.get_trending_topics()` 使用。  

### 4.3 输出目录（运行期生成）
- 结构：`output/2025年02月18日/txt/2025-02-18-10-00-00.txt`。  
- `ParserService.parse_txt_file()` 读取并产出 `{platform_id: {title: {ranks[], url, mobileUrl}}}`、`id_to_name`。  
- `DataService.get_available_date_range()` 扫描该目录，供搜索/报表自动限定日期。  

---

## 5. MCP 模块速查

### 5.1 `server.py`
- 创建 `FastMCP('trendradar-news')`，注册 13 个工具（数据查询、搜索、分析、配置、系统）。  
- `run_server()` 支持 `stdio`（默认）和 `http`（端口 3333，路径 `/mcp`），启动时打印可用工具列表。  

### 5.2 服务层 `services/`
| 模块 | 职责 |
| --- | --- |
| `parser_service.py` | 负责解析 txt/YAML/词表；支持自然语言日期 → 目录映射；容错式读取。 |
| `data_service.py` | 聚合解析后数据，对外提供 `get_latest_news / get_news_by_date / search / trending / config / system_status` 等；引入缓存。 |
| `cache_service.py` | 简单 TTL 缓存，`get_cache()` 提供全局单例，`get_stats()` 用于健康检查。 |

### 5.3 工具层 `tools/`
- **DataQueryTools (`tools/data_query.py`)**  
  - `get_latest_news` / `get_news_by_date` / `get_trending_topics`。  
  - 统一返回结构 `{success, news/topics, total, ...}`，并对 `platforms/limit/mode/date_query` 做强校验。  

- **AnalyticsTools (`tools/analytics.py`)**  
  - `analyze_topic_trend_unified`: `trend/lifecycle/viral/predict` 四模式，基于历史出现次数与窗口阈值。  
  - `analyze_data_insights_unified`: 平台对比、活跃度、关键词共现。  
  - `analyze_sentiment`: 采集新闻 + 权重排序 + 生成提示词。  
  - `find_similar_news`: `SequenceMatcher` 计算相似度。  
  - `generate_summary_report`: 输出 daily/weekly Markdown。  
  - 内置 `calculate_news_weight()`（60/30/10）与若干 `_extract_keywords`、`_create_sentiment_analysis_prompt` 辅助方法。  

- **SearchTools (`tools/search_tools.py`)**  
  - `search_news_unified`: `keyword`（直接匹配）、`fuzzy`（相似度阈值 + 中文停用词）、`entity`（实体聚合）。  
  - `search_related_news_history`: 以参考标题为种子，在「昨天/上周/上月/custom」窗口内找相似新闻。  
  - 公共辅助：停用词表、`_extract_keywords`、`_match_similarity` 等。  

- **ConfigManagementTools (`tools/config_mgmt.py`)**  
  - `get_current_config(section)`：直接包装 `DataService.get_current_config()`，支持 `all/crawler/push/keywords/weights`。  

- **SystemManagementTools (`tools/system.py`)**  
  - `get_system_status`: 汇报版本、数据跨度、缓存统计。  
  - `trigger_crawl`: 读取 `config.yaml` → 调用 NewsNow API → 可选 `save_to_local`（写入 `output/`）。该方法集成代理、重试、排名记录及 `include_url` 控制。  
- **MemeCNTools (`tools/meme_cn.py`)**  
  - `get_latest_cn_memes`: 聚合最新中文梗（自动去重，可按源过滤）。  
  - `search_cn_memes`: 在最近 N 天内按关键词检索梗条目。  
  - `analyze_cn_meme_trend`: 输出时间序列 + TOP 梗列表，支持关键词/源过滤。  
- **MemeENTools (`tools/meme_en.py`)**  
  - `get_latest_en_memes` / `search_en_memes`: 与中文工具同款，但面向 Reddit / KYM / Imgflip / Urban Dictionary。  
  - `analyze_en_meme_trend`: 聚合最近 N 天英文梗趋势。  

### 5.4 通用工具 `utils/`
- `validators.py`: 平台/日期/limit/模式等统一校验；动态读取 `config.yaml`；支持自然语言日期 (`validate_date_query`)。  
- `date_parser.py`: 解析「今天/昨天/N天前/上周一/2025-02-18/10月1日」等，并具备未来日期、过久日期防护。  
- `errors.py`: 自定义异常（`MCPError` 基类 + `DataNotFoundError`、`InvalidParameterError`、`CrawlTaskError`、`FileParseError` 等）。  

---

## 6. 数据模型 & 算法备忘
- **新闻条目 (DataService)**  
  ```jsonc
  {
    "title": "...", "platform": "weibo", "platform_name": "微博",
    "rank": 1, "avg_rank": 2.3, "count": 4,
    "timestamp"/"date": "2025-02-18 10:00:00",
    "url": "...", "mobileUrl": "..."
  }
  ```
- **权重计算 (`calculate_news_weight`)**  
  - `rank_weight = mean(11 - min(rank,10)) * 0.6`  
  - `frequency_weight = min(count,10)*10 * 0.3`  
  - `hotness_weight = (高排名<=5次数 / 总次数 * 100) * 0.1`  
  - 结果用于排序、情感分析样本挑选等。  
- **缓存策略**：  
  - 最新数据 15 分钟、历史查询 30/60 分钟（`DataService`, `ParserService`）。  
  - `CacheService.get_stats()` 暴露缓存年龄。  
- **关键词共现**：简单分词（基于正则+停用词），统计两两组合频次，支持 `min_frequency` 和 `top_n`。  
- **自然语言日期**：`DateParser` 支持中文/英文相对日期、星期表达与 yyyy-mm-dd/中文日期。  
- **梗去重**：`meme_ingestor/deduplicator.py` 先按 slug 聚类，再可选调用 OpenAI `responses` 接口（需 `OPENAI_API_KEY`）合并描述与标签。  

---

## 7. 运行与部署
- **本地爬虫**：`uv run python main.py` 或直接 `python main.py`（需先复制配置和关注词）。  
- **Meme Ingestor**：`uv run python meme_ingestor/main.py --group zh`（中文梗默认源），`--group en`（英文源），或 `--group all` 并按需使用 `--sources` 精细控制。默认支持 `.venv/bin/python`。  
- **MCP 服务器**：  
  - Stdio（Cherry Studio 推荐）：`uv run python mcp_server/server.py`。  
  - HTTP：`uv run python mcp_server/server.py --transport http --port 3333`。  
  - `pyproject.toml` 暴露 `trendradar = mcp_server.server:run_server` 脚本入口。  
- **Meme Digest**：`uv run python meme_ingestor/digest_cli.py --languages zh en --notify` 或 `./start-digest.sh --languages zh en`（需要 `.env` 中的 OpenAI/Feishu/Email 配置）。  
- **Docker**：`docker/` 目录提供 `Dockerfile` + `docker-compose.yml`，使用 `supercronic` 作为 PID 1 管理定时任务；`docker/manage.py` 可查看状态/手动触发。  
- **脚本**：`setup-mac.sh`、`setup-windows*.bat` 安装依赖；`start-http.*` 简化 HTTP 模式启动。  

---

## 8. 扩展指引（给 Agent）
1. **新增数据源/平台**：在 `config/config.yaml` 添加 `platforms`，`validators.get_supported_platforms()` 会自动读取；若需要自定义解析格式，扩展 `ParserService.parse_txt_file()`。  
2. **新增 MCP 工具**：在 `mcp_server/tools/` 创建类或在现有类添加方法 → 在 `server.py` 上使用 `@mcp.tool` 装饰器注册 → 复用 `DataService`／`ParserService`。  
3. **调整权重或筛选逻辑**：修改 `config/weight` 或 `calculate_news_weight`，必要时同步文档提醒；关注词逻辑在 `frequency_words.txt` + `DataService.get_trending_topics()`。  
4. **扩展搜索/分析算法**：  
   - 模糊搜索：改进 `SearchTools._search_by_fuzzy_mode` 的 `SequenceMatcher`/阈值策略。  
   - 趋势分析：在 `AnalyticsTools` 内新增模式或利用 `get_available_date_range()` 执行更长跨度统计。  
5. **复用缓存**：所有耗时 IO（解析、统计）建议调用 `get_cache()`，遵守 TTL。  
6. **错误处理**：统一抛出 `MCPError` 子类（便于前端展示 `code/message/suggestion`）。  

---

## 9. 依赖与外部服务
- **Python 运行时**：>=3.10。核心依赖见 `pyproject.toml` / `requirements.txt`：`requests`, `pytz`, `PyYAML`, `fastmcp`, `websockets`, `tenacity`, `openai`。  
- **外部 API**：`newsnow.busiyi.world`（新闻）、`happydict.cn`/`dailyhot.ai`/`moyuoo.com`/`yougengbaike.com`（中文梗）、`knowyourmeme.com`、Reddit、`api.imgflip.com`、`api.urbandictionary.com` 等（梗数据）。  
- **通知渠道**：飞书/钉钉/企微/Telegram/Email/ntfy；需要在配置或环境变量中提供密钥。  
- **MCP 客户端**：Cherry Studio、Claude Desktop 等，遵循 Model Context Protocol。  

---

> 建议：在为 AI 规划新功能时，首先确认目标属于「数据获取、搜索/分析、配置、系统控制」哪一层，再在相应工具/服务中扩展；复用现有校验和缓存可以显著降低实现成本。欢迎在 `agents.md` 基础上补充具体需求/方案，方便后续协作。 
