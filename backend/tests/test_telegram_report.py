"""Unit tests for telegram_report.py."""

from datetime import datetime, timedelta, timezone

from telegram_report import build_telegram_report_text, send_telegram_message

IST = timezone(timedelta(hours=3))


class TestTelegramReport:
    def test_build_telegram_report_text_formats_counts_and_cities(self):
        now = datetime(2026, 12, 25, 16, 30, tzinfo=IST)
        tokens = [
            {
                "enabled": True,
                "tracked_cities": ["Düzce"],
                "created_at": (now - timedelta(minutes=45)).isoformat(),
                "updated_at": (now - timedelta(minutes=45)).isoformat(),
            },
            {
                "enabled": True,
                "tracked_cities": ["Kahramanmaraş"],
                "created_at": (now - timedelta(hours=4)).isoformat(),
                "updated_at": (now - timedelta(hours=4)).isoformat(),
            },
            {
                "enabled": False,
                "tracked_cities": ["Niğde"],
                "created_at": (now - timedelta(days=5)).isoformat(),
                "updated_at": (now - timedelta(hours=3)).isoformat(),
            },
        ]
        signal = {
            "summary": "Motorin ↓ 3,5 TL",
            "analysis": {"ai": {"timing": "15 Aralık Salı gecesi"}},
        }
        logs = [{"sent_count": 18}]

        text = build_telegram_report_text(tokens, signal, logs, now=now)

        assert "Aktif Cihaz:</b> 2" in text
        assert "Toplam kayıt: 3" in text
        assert "Son 2 Saat:</b> +1 (Düzce)" in text
        assert "Son 24 Saat:</b> +2 (Düzce, Kahramanmaraş)" in text
        assert "Son 24s Pasif/Silen:</b> 1" in text
        assert "Motorin ↓ 3,5 TL (15 Aralık Salı gecesi)" in text
        assert "1 gönderim (son: 18 cihaz)" in text

    def test_send_telegram_message_posts_html_payload(self, monkeypatch):
        captured = {}

        class FakeResp:
            def raise_for_status(self):
                return None

            def json(self):
                return {"ok": True}

        def fake_post(url, json=None, timeout=None):
            captured["url"] = url
            captured["json"] = json
            captured["timeout"] = timeout
            return FakeResp()

        monkeypatch.setattr("telegram_report.requests.post", fake_post)

        res = send_telegram_message("123:ABC", "999", "<b>Test</b>")

        assert res == {"ok": True}
        assert captured["url"] == "https://api.telegram.org/bot123:ABC/sendMessage"
        assert captured["json"]["chat_id"] == "999"
        assert captured["json"]["parse_mode"] == "HTML"
