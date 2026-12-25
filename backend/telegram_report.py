"""Send periodic Yakıt Radar user & signal summary reports to Telegram."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()


def resolve_istanbul_timezone():
    try:
        return ZoneInfo("Europe/Istanbul")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=3))


ISTANBUL_TZ = resolve_istanbul_timezone()


def _parse_iso(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ISTANBUL_TZ)
    return dt.astimezone(ISTANBUL_TZ)


def _format_city_list(rows: list[dict[str, Any]], max_items: int = 8) -> str:
    cities: list[str] = []
    for row in rows:
        raw = row.get("tracked_cities") or []
        if isinstance(raw, list) and raw:
            cities.append(str(raw[0]))
    if not cities:
        return "Yok"
    if len(cities) <= max_items:
        return ", ".join(cities)
    return f"{', '.join(cities[:max_items])} (+{len(cities) - max_items})"


def build_telegram_report_text(
    tokens: list[dict[str, Any]],
    latest_signal: dict[str, Any] | None,
    sent_logs_24h: list[dict[str, Any]],
    now: datetime | None = None,
) -> str:
    now_local = (now or datetime.now(ISTANBUL_TZ)).astimezone(ISTANBUL_TZ)
    cutoff_2h = now_local - timedelta(hours=2)
    cutoff_24h = now_local - timedelta(hours=24)

    total = len(tokens)
    active = [t for t in tokens if t.get("enabled") is True]
    disabled = [t for t in tokens if t.get("enabled") is False]

    new_2h = [
        t for t in tokens
        if (_parse_iso(t.get("created_at")) or datetime.min.replace(tzinfo=ISTANBUL_TZ)) >= cutoff_2h
    ]
    new_24h = [
        t for t in tokens
        if (_parse_iso(t.get("created_at")) or datetime.min.replace(tzinfo=ISTANBUL_TZ)) >= cutoff_24h
    ]
    disabled_24h = [
        t for t in disabled
        if (_parse_iso(t.get("updated_at")) or datetime.min.replace(tzinfo=ISTANBUL_TZ)) >= cutoff_24h
    ]

    signal_line = "Veri yok"
    if isinstance(latest_signal, dict):
        summary = latest_signal.get("summary") or "Değişiklik yok"
        ai_timing = ((latest_signal.get("analysis") or {}).get("ai") or {}).get("timing")
        signal_line = f"{summary} ({ai_timing})" if ai_timing else summary

    notif_count = len(sent_logs_24h)
    last_notif_sent = sent_logs_24h[0].get("sent_count", 0) if sent_logs_24h else 0

    lines = [
        f"📊 <b>Yakıt Radar Raporu</b> · {now_local.strftime('%d.%m.%Y %H:%M')}",
        "",
        f"📱 <b>Aktif Cihaz:</b> {len(active)} <i>(Toplam kayıt: {total})</i>",
        f"🆕 <b>Son 2 Saat:</b> +{len(new_2h)} ({_format_city_list(new_2h)})",
        f"📅 <b>Son 24 Saat:</b> +{len(new_24h)} ({_format_city_list(new_24h)})",
        f"🗑️ <b>Son 24s Pasif/Silen:</b> {len(disabled_24h)}",
        "",
        f"⛽ <b>Son Sinyal:</b> {signal_line}",
        f"🔔 <b>Son 24s Bildirim:</b> {notif_count} gönderim (son: {last_notif_sent} cihaz)",
    ]
    return "\n".join(lines)


def send_telegram_message(bot_token: str, chat_id: str, text: str) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def main() -> int:
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not supabase_url or not supabase_key:
        raise RuntimeError("SUPABASE_URL ve SUPABASE_SERVICE_ROLE_KEY gerekli.")
    if not bot_token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN ve TELEGRAM_CHAT_ID gerekli.")

    client = create_client(supabase_url, supabase_key)
    tokens_res = (
        client.table("push_tokens")
        .select("enabled, tracked_cities, created_at, updated_at")
        .order("created_at", desc=True)
        .execute()
    )
    signal_res = (
        client.table("market_signals")
        .select("summary, analysis, calculated_at")
        .order("id", desc=True)
        .limit(1)
        .execute()
    )
    cutoff_24h_iso = (datetime.now(ISTANBUL_TZ) - timedelta(hours=24)).isoformat()
    logs_res = (
        client.table("notification_logs")
        .select("sent_count, created_at")
        .eq("status", "sent")
        .gte("created_at", cutoff_24h_iso)
        .order("id", desc=True)
        .execute()
    )

    tokens = getattr(tokens_res, "data", None) or []
    signal_rows = getattr(signal_res, "data", None) or []
    logs = getattr(logs_res, "data", None) or []

    text = build_telegram_report_text(
        tokens,
        signal_rows[0] if signal_rows else None,
        logs,
    )
    send_telegram_message(bot_token, chat_id, text)
    print(f"Telegram raporu gonderildi (aktif={sum(1 for t in tokens if t.get('enabled'))}, toplam={len(tokens)}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
