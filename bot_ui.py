"""Formatting and progress helpers for Telegram bot responses."""

import asyncio


class BotUI:
    """Provide compact, Telegram-friendly formatting helpers."""

    EMOJIS = {
        "loading": ["⏳", "⌛"],
        "scan": "🔍",
        "success": "✅",
        "error": "❌",
        "warning": "⚠️",
        "info": "ℹ️",
        "check": "✓",
        "cross": "✗",
        "bullet": "•",
        "chart": "📊",
        "doc": "📄",
        "tools": "🔧",
        "package": "📦",
    }

    @staticmethod
    def escape_markdown(text: str) -> str:
        for char in r"_*[]()~`>#+-=|{}.!":
            text = text.replace(char, f"\\{char}")
        return text

    @staticmethod
    def create_progress_bar(current: int, total: int, width: int = 10) -> str:
        if total == 0:
            return "▱" * width

        filled = round((current / total) * width)
        percentage = int((current / total) * 100)
        return f"{'▰' * filled}{'▱' * (width - filled)} {percentage}%"

    @staticmethod
    async def animate_scanning(message, url: str) -> None:
        progress = (
            ("0%", "▱"),
            ("20%", "▰▰"),
            ("40%", "▰▰▰▰"),
            ("60%", "▰▰▰▰▰▰"),
            ("80%", "▰▰▰▰▰▰▰▰"),
            ("100%", "▰▰▰▰▰▰▰▰▰▰"),
        )
        for percentage, bar in progress:
            try:
                await message.edit_text(f"🔍 Scanning {url}\n{bar:<10} {percentage}")
                await asyncio.sleep(0.3)
            except Exception:
                break

    @staticmethod
    def format_scan_result(result: dict) -> str:
        lines = ["━" * 30, "🎯 Scan Complete", "━" * 30]
        if result.get("url"):
            lines.extend((f"🔗 URL: {result['url']}", ""))
        if result.get("status"):
            status = "✅" if result["status"] == "success" else "❌"
            lines.extend((f"{status} Status: {result['status']}", ""))
        if result.get("summary"):
            lines.extend(("📊 Summary", "─" * 25))
            lines.extend(
                f"• {key}: {value}" for key, value in result["summary"].items()
            )
        return "\n".join(lines)

    @staticmethod
    def format_batch_result(results: list, total_time: float) -> str:
        successful = sum(result.get("status") == "success" for result in results)
        lines = [
            "━" * 30,
            "🎉 Batch Scan Complete",
            "━" * 30,
            f"📊 Total Scans: {len(results)}",
            f"✅ Successful: {successful}",
            f"❌ Failed: {len(results) - successful}",
            f"⏱️ Time: {total_time:.1f}s",
            "",
            "🔗 Scanned URLs",
            "─" * 25,
        ]
        for index, result in enumerate(results[:10], 1):
            status = "✓" if result.get("status") == "success" else "✗"
            url = BotUI.escape_markdown(str(result.get("url", "Unknown"))[:50])
            lines.append(f"{index}. {status} {url}")
        if len(results) > 10:
            lines.append(f"... and {len(results) - 10} more")
        return "\n".join(lines)

    @staticmethod
    def format_deep_scan_result(result: dict) -> str:
        lines = ["━" * 30, "🔬 Deep Scan Complete", "━" * 30]
        if result.get("base_url"):
            lines.append(f"🌐 Base URL: {result['base_url']}")
        if result.get("pages_scanned"):
            lines.append(f"📄 Pages Scanned: {result['pages_scanned']}")
        if result.get("max_depth_reached"):
            lines.append(f"📊 Max Depth: {result['max_depth_reached']}")
        if result.get("visited_urls"):
            lines.extend(("", "🔗 Visited Pages", "─" * 25))
            for index, url in enumerate(result["visited_urls"][:8], 1):
                safe_url = BotUI.escape_markdown(url[:60])
                lines.append(f"{index}. {safe_url}")
            if len(result["visited_urls"]) > 8:
                lines.append(f"... and {len(result['visited_urls']) - 8} more")
        return "\n".join(lines)
