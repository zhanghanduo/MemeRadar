"""
Command-line entrypoint for Meme ingestion (Chinese sources).
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if PROJECT_ROOT.as_posix() not in sys.path:
    sys.path.insert(0, PROJECT_ROOT.as_posix())

from meme_ingestor.registry import MemeSourceRegistry
from meme_ingestor.storage import build_output_path, persist_records
from meme_ingestor.sources import register_default_sources


def load_config(config_path: Path) -> Dict:
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def pick_sources(raw_config: Dict, requested: List[str], group: str) -> List[Dict]:
    all_sources = raw_config.get("meme_sources", [])
    indexed = {src["id"]: src for src in all_sources if src.get("id")}
    defaults_conf = raw_config.get("meme_ingestor", {}).get("default_groups")

    if requested:
        source_ids = requested
    else:
        if group == "all" and defaults_conf:
            merged = []
            for ids in defaults_conf.values():
                merged.extend(ids)
            source_ids = merged
        elif defaults_conf:
            source_ids = defaults_conf.get(group, [])
        else:
            source_ids = raw_config.get("meme_ingestor", {}).get("default_sources", [])

    if not source_ids:
        raise ValueError(f"未配置 group={group} 对应的默认源，请使用 --sources 手动指定")

    # 去重同时保持顺序
    seen = set()
    unique_ids = []
    for source_id in source_ids:
        if source_id not in seen:
            unique_ids.append(source_id)
            seen.add(source_id)

    source_ids = unique_ids
    result = []
    for source_id in source_ids:
        if source_id not in indexed:
            raise ValueError(f"未在 config.yaml 中找到 meme source: {source_id}")
        result.append(indexed[source_id])
    return result


def run_once(args) -> None:
    project_root = Path(args.project_root).resolve()
    config_path = Path(args.config_path or project_root / "config/config.yaml")
    config = load_config(config_path)

    meme_domain = config.get("data_domains", {}).get("memes", {})
    output_root = meme_domain.get("output_root", "output/memes")
    language_default = meme_domain.get("default_language", "zh")
    output_root_path = (project_root / output_root).resolve()

    sources_cfg = pick_sources(config, args.sources, args.group)

    registry = MemeSourceRegistry()
    register_default_sources(registry)

    results = []
    for entry in sources_cfg:
        source_id = entry["id"]
        language = entry.get("language", language_default)
        print(f"[INFO] 拉取源: {source_id} (lang={language})")
        source = registry.create(
            source_id,
            language=language,
            source_type=entry.get("type", ""),
            config=entry,
        )
        records = source.run()
        print(f"[INFO] {source_id} 规范化 {len(records)} 条记录")
        if not args.dry_run and records:
            destination = build_output_path(
                root=output_root_path,
                language=language,
                source_id=source_id,
                timestamp=datetime.now(),
            )
            persist_records(records, destination)
            print(f"[INFO] 保存文件: {destination.relative_to(project_root)}")
        results.extend(records)

    if args.dry_run:
        print(f"[DRY-RUN] 共生成 {len(results)} 条记录，未写入磁盘。")


def build_parser():
    parser = argparse.ArgumentParser(description="Meme Radar - Chinese meme ingestion")
    parser.add_argument(
        "--config-path",
        help="自定义 config.yaml 路径，默认使用项目内 config/config.yaml",
    )
    parser.add_argument(
        "--project-root",
        default=str(Path(__file__).resolve().parents[1]),
        help="项目根路径（默认自动推断）",
    )
    parser.add_argument(
        "--sources",
        nargs="+",
        default=[],
        help="指定要拉取的 meme 源 ID，默认使用 config 中的 default_sources",
    )
    parser.add_argument(
        "--group",
        choices=["zh", "en", "all"],
        default="zh",
        help="使用配置中预设的源分组，默认为 zh",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅打印统计信息，不写入输出目录",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    run_once(args)


if __name__ == "__main__":
    main()
