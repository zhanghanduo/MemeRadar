"""
Generate meme digest Markdown (zh/en) and optionally push notifications.
"""

from __future__ import annotations

import argparse
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, List, Sequence

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if PROJECT_ROOT.as_posix() not in sys.path:
    sys.path.insert(0, PROJECT_ROOT.as_posix())

from mcp_server.services.meme_service import MemeDataService  # noqa: E402
from mcp_server.services.meme_analytics import MemeAnalyticsService  # noqa: E402
from mcp_server.utils.errors import DataNotFoundError  # noqa: E402


def load_config(config_path: Path) -> Dict:
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def gather_digest_data(
    language: str,
    top_n: int,
    days: int,
    service: MemeDataService,
    analytics: MemeAnalyticsService,
) -> Dict:
    try:
        latest = service.get_latest_memes(language=language, limit=top_n * 2)
    except DataNotFoundError:
        latest = {
            "language": language,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total": 0,
            "unique": 0,
            "memes": [],
        }

    try:
        trend = analytics.analyze_trend(language=language, days=days, top_n=top_n)
    except DataNotFoundError:
        trend = {"top_memes": [], "time_series": []}

    top_memes = trend.get("top_memes", [])
    time_series = trend.get("time_series", [])
    summary_lines = [
        f"- Captured {latest.get('total', 0)} raw entries, "
        f"{latest.get('unique', latest.get('total', 0))} unique after dedup.",
        f"- Latest snapshot date: {latest.get('date')}",
    ]
    if top_memes:
        summary_lines.append(
            f"- Leading meme: {top_memes[0]['title']} ({top_memes[0]['occurrences']} mentions)."
        )

    source_note = ", ".join(
        sorted({item.get("source_id", "unknown") for item in latest.get("memes", [])})
    ) or "N/A"

    return {
        "date": latest.get("date", datetime.now().strftime("%Y-%m-%d")),
        "top_n": top_n,
        "days": days,
        "summary_block": "\n".join(summary_lines),
        "top_memes": top_memes,
        "time_series": time_series,
        "source_note": source_note,
    }


def render_digest(language: str, data: Dict, template_dir: Path) -> str:
    template_file = template_dir / (
        "meme_digest_zh.md" if language == "zh" else "meme_digest_en.md"
    )
    if not template_file.exists():
        raise FileNotFoundError(f"未找到模板: {template_file}")

    with template_file.open("r", encoding="utf-8") as handle:
        template = handle.read()

    top_lines = []
    for idx, meme in enumerate(data["top_memes"], start=1):
        samples = meme.get("samples") or []
        sample_text = samples[0]["summary"] if samples else ""
        top_lines.append(
            f"{idx}. **{meme['title']}** — {meme['occurrences']} mentions; sample: `{sample_text}`"
        )

    trend_lines = [f"- {point['date']}: {point['count']} items" for point in data["time_series"]]

    replacements = {
        "{{DATE}}": data["date"],
        "{{TOP_N}}": str(data["top_n"]),
        "{{DAYS}}": str(data["days"]),
        "{{SUMMARY_BLOCK}}": data["summary_block"],
        "{{TOP_LIST}}": "\n".join(top_lines) or "_No data_",
        "{{TREND_SECTION}}": "\n".join(trend_lines) or "_No data_",
        "{{SOURCE_NOTE}}": data["source_note"],
    }

    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)
    return rendered


def save_digest(content: str, language: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"meme_digest_{language}_{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
    path = output_dir / filename
    path.write_text(content, encoding="utf-8")
    return path


def notify_feishu(webhook: str, content: str) -> None:
    resp = requests.post(
        webhook,
        json={
            "msg_type": "text",
            "content": {"text": content[:4000]},
        },
        timeout=10,
    )
    resp.raise_for_status()


def notify_email(config: Dict, subject: str, content: str) -> None:
    email_cfg = config.get("notification", {}).get("webhooks", {})
    sender = email_cfg.get("email_from")
    password = email_cfg.get("email_password")
    recipients = email_cfg.get("email_to")
    if not (sender and password and recipients):
        raise ValueError("邮件配置不完整，无法发送 digest")

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipients
    msg["Subject"] = subject
    msg.attach(MIMEText(content, "plain", "utf-8"))

    server = email_cfg.get("email_smtp_server") or "smtp.gmail.com"
    port = int(email_cfg.get("email_smtp_port") or 587)
    with smtplib.SMTP(server, port) as smtp:
        smtp.starttls()
        smtp.login(sender, password)
        smtp.send_message(msg)


def maybe_notify(config: Dict, language: str, content: str, destinations: Sequence[str]) -> None:
    webhooks = config.get("notification", {}).get("webhooks", {})
    for dest in destinations:
        if dest == "feishu":
            webhook = webhooks.get("feishu_url")
            if webhook:
                notify_feishu(webhook, content)
        elif dest == "email":
            notify_email(config, f"MemeRadar Digest ({language})", content)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate meme digest Markdown")
    parser.add_argument(
        "--config-path",
        default=str(PROJECT_ROOT / "config" / "config.yaml"),
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--languages",
        nargs="+",
        default=["zh"],
        choices=["zh", "en"],
        help="Languages to include in the digest",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=5,
        help="Top N memes to display",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of days for the trend window",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "reports"),
        help="Directory to store generated digests",
    )
    parser.add_argument(
        "--notify",
        action="store_true",
        help="Send digest via configured notification channels (Feishu / email)",
    )
    parser.add_argument(
        "--notify-channels",
        nargs="+",
        default=["feishu"],
        help="Notification channels to use when --notify is set",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    config = load_config(Path(args.config_path))
    service = MemeDataService(project_root=str(PROJECT_ROOT))
    analytics = MemeAnalyticsService(project_root=str(PROJECT_ROOT))
    template_dir = PROJECT_ROOT / "templates"
    output_dir = Path(args.output_dir).resolve()

    for language in args.languages:
        data = gather_digest_data(
            language=language,
            top_n=args.top_n,
            days=args.days,
            service=service,
            analytics=analytics,
        )
        rendered = render_digest(language, data, template_dir)
        saved_path = save_digest(rendered, language, output_dir)
        print(f"[INFO] Digest saved: {saved_path.relative_to(PROJECT_ROOT)}")
        if args.notify:
            maybe_notify(config, language, rendered, args.notify_channels)
            print(f"[INFO] Notification sent for language: {language}")


if __name__ == "__main__":
    main()
