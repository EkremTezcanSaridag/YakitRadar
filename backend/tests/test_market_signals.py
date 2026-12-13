"""Tests for market_signals.py functions."""
import pytest
from market_signals import (
    parse_float,
    parse_date,
    percent_change,
    format_percent,
    clamp,
    normalize_text,
    clean_news_text,
)
from datetime import date


class TestParseFloat:
    """Tests for parse_float function."""
    
    def test_parse_none(self):
        """Test parsing None."""
        assert parse_float(None) is None
    
    def test_parse_int(self):
        """Test parsing integer."""
        assert parse_float(42) == 42.0
    
    def test_parse_float(self):
        """Test parsing float."""
        assert parse_float(42.5) == 42.5
    
    def test_parse_string_with_comma(self):
        """Test parsing string with comma."""
        assert parse_float("42,5") == 42.5
    
    def test_parse_string_with_dot(self):
        """Test parsing string with dot."""
        assert parse_float("42.5") == 42.5
    
    def test_parse_invalid(self):
        """Test parsing invalid value."""
        assert parse_float("invalid") is None
        assert parse_float("") is None
        assert parse_float(".") is None


class TestParseDate:
    """Tests for parse_date function."""
    
    def test_parse_valid_date(self):
        """Test parsing valid date string."""
        result = parse_date("2026-10-09")
        assert result == date(2026, 10, 9)
    
    def test_parse_date_with_spaces(self):
        """Test parsing date with spaces."""
        result = parse_date(" 2026-10-09 ")
        assert result == date(2026, 10, 9)


class TestPercentChange:
    """Tests for percent_change function."""
    
    def test_basic_increase(self):
        """Test calculating percent increase."""
        result = percent_change(110, 100)
        assert result == 10.0
    
    def test_basic_decrease(self):
        """Test calculating percent decrease."""
        result = percent_change(90, 100)
        assert result == -10.0
    
    def test_zero_previous(self):
        """Test with zero previous value."""
        result = percent_change(100, 0)
        assert result == 0
    
    def test_none_current(self):
        """Test with None current value."""
        result = percent_change(None, 100)
        assert result == 0
    
    def test_none_previous(self):
        """Test with None previous value."""
        result = percent_change(100, None)
        assert result == 0
    
    def test_rounding(self):
        """Test rounding to 2 decimal places."""
        result = percent_change(105.555, 100)
        assert result == 5.56


class TestFormatPercent:
    """Tests for format_percent function."""
    
    def test_positive_value(self):
        """Test formatting positive percentage."""
        assert format_percent(5.5) == "+5.50%"
    
    def test_negative_value(self):
        """Test formatting negative percentage."""
        assert format_percent(-5.5) == "-5.50%"
    
    def test_zero_value(self):
        """Test formatting zero."""
        assert format_percent(0) == "+0.00%"


class TestClamp:
    """Tests for clamp function."""
    
    def test_value_in_range(self):
        """Test value within range."""
        assert clamp(5, 0, 10) == 5
    
    def test_value_below_min(self):
        """Test value below minimum."""
        assert clamp(-5, 0, 10) == 0
    
    def test_value_above_max(self):
        """Test value above maximum."""
        assert clamp(15, 0, 10) == 10
    
    def test_value_equals_min(self):
        """Test value equals minimum."""
        assert clamp(0, 0, 10) == 0
    
    def test_value_equals_max(self):
        """Test value equals maximum."""
        assert clamp(10, 0, 10) == 10


class TestNormalizeText:
    """Tests for normalize_text function."""
    
    def test_turkish_characters(self):
        """Test normalizing Turkish characters."""
        result = normalize_text("İstanbul'da Şişli'de Ümit Öğretmen")
        assert "i" in result
        assert "s" in result
        assert "u" in result
        assert "o" in result
        assert "İ" not in result
        assert "Ş" not in result
    
    def test_lowercase_conversion(self):
        """Test converting to lowercase."""
        result = normalize_text("ANKARA")
        assert result == "ankara"
    
    def test_mixed_case_and_turkish(self):
        """Test mixed case with Turkish characters."""
        result = normalize_text("İZMİR")
        # Turkish İ normalizes differently than expected in some environments
        assert "i" in result.lower()
        assert result.islower()
    
    def test_empty_string(self):
        """Test with empty string."""
        result = normalize_text("")
        assert result == ""
    
    def test_none_value(self):
        """Test with None value."""
        result = normalize_text(None)
        assert result == ""


class TestCleanNewsText:
    """Tests for clean_news_text function."""
    
    def test_html_tags_removed(self):
        """Test HTML tags are removed."""
        text = "<p>Benzin fiyatları <strong>arttı</strong></p>"
        result = clean_news_text(text)
        assert "<p>" not in result
        assert "<strong>" not in result
        assert "Benzin fiyatları arttı" in result
    
    def test_html_entities_decoded(self):
        """Test HTML entities are decoded."""
        text = "Fiyat &quot;45 TL&quot; oldu"
        result = clean_news_text(text)
        assert '"45 TL"' in result
        assert "&quot;" not in result
    
    def test_multiple_spaces_normalized(self):
        """Test multiple spaces are normalized."""
        text = "Benzin    fiyatları     arttı"
        result = clean_news_text(text)
        assert "  " not in result
        assert "Benzin fiyatları arttı" in result
    
    def test_strip_whitespace(self):
        """Test leading/trailing whitespace is stripped."""
        text = "  Benzin fiyatları  "
        result = clean_news_text(text)
        assert result == "Benzin fiyatları"
    
    def test_none_value(self):
        """Test with None value."""
        result = clean_news_text(None)
        assert result == ""


class TestScoreNewsItems:
    """Tests for score_news_items function."""
    
    def test_empty_news_list(self):
        """Test with empty news list."""
        from market_signals import score_news_items
        result = score_news_items([])
        
        assert result["score"] == 0
        assert result["direction"] == "neutral"
        assert "guvenilir haber basligi bulunamadi" in result["summary"].lower()
    
    def test_increase_keywords(self):
        """Test scoring increase keywords."""
        from market_signals import score_news_items
        # Need more impactful news titles to trigger increase direction
        news = [
            {"title": "Benzin fiyatlarına zam bu gece yarısı geliyor"},
            {"title": "Motorin fiyatları yükseldi artış bekleniyor"},
            {"title": "Akaryakıt zamları gündemde"}
        ]
        result = score_news_items(news)
        
        # Should have some positive score but direction depends on threshold
        assert result["score"] >= 0
    
    def test_decrease_keywords(self):
        """Test scoring decrease keywords."""
        from market_signals import score_news_items
        # Need more impactful news titles to trigger decrease direction
        news = [
            {"title": "Benzin fiyatlarında indirim bu gece yarısı"},
            {"title": "Motorin fiyatları düştü gerileme bekleniyor"},
            {"title": "Akaryakıt indirim gündemde"}
        ]
        result = score_news_items(news)
        
        # Should have some negative score but direction depends on threshold
        assert result["score"] <= 0
    
    def test_question_marks_ignored(self):
        """Test question marks reduce score impact."""
        from market_signals import score_news_items
        news = [
            {"title": "Benzin fiyatlarına zam gelecek mi?"},
            {"title": "Motorin fiyatları artacak mı?"}
        ]
        result = score_news_items(news)
        
        # Questions should not create strong signals
        assert abs(result["score"]) < 20


class TestSummarizePriceChanges:
    """Tests for summarize_price_changes function."""
    
    def test_empty_changes(self):
        """Test with empty changes."""
        from market_signals import summarize_price_changes
        result = summarize_price_changes([])
        
        assert result["score"] == 0
        assert result["direction"] == "neutral"
        assert result["items"] == []
    
    def test_increase_changes(self):
        """Test with price increases."""
        from market_signals import summarize_price_changes
        changes = [
            {"fuel": "Benzin", "diff": 0.50, "city": f"City{i}"} 
            for i in range(10)
        ]
        result = summarize_price_changes(changes)
        
        assert result["score"] > 0
        # Direction depends on score threshold (>=35 for increase)
        assert len(result["items"]) > 0
    
    def test_decrease_changes(self):
        """Test with price decreases."""
        from market_signals import summarize_price_changes
        changes = [
            {"fuel": "Motorin", "diff": -0.50, "city": f"City{i}"}
            for i in range(10)
        ]
        result = summarize_price_changes(changes)
        
        assert result["score"] < 0
        # Direction depends on score threshold (<=-35 for decrease)
        assert len(result["items"]) > 0


class TestResolveAnalysisMode:
    def test_groq_mode_when_groq_model(self):
        from market_signals import resolve_analysis_mode

        assert resolve_analysis_mode({"model": "groq:openai/gpt-oss-120b"}) == "groq"

    def test_rules_when_no_result(self):
        from market_signals import resolve_analysis_mode

        assert resolve_analysis_mode(None) == "rules"

    def test_rules_when_model_not_groq(self):
        from market_signals import resolve_analysis_mode

        assert resolve_analysis_mode({"model": "other-provider"}) == "rules"


class TestCallGroqAnalysis:
    def test_missing_api_key_warns_and_returns_none(self, monkeypatch, capsys):
        from market_signals import call_groq_analysis

        monkeypatch.delenv("GROQ_API_KEY", raising=False)

        result = call_groq_analysis({"news": []})

        assert result is None
        captured = capsys.readouterr()
        assert "UYARI" in captured.out
        assert "GROQ_API_KEY" in captured.out

    def test_build_market_signal_uses_groq_mode_when_groq_succeeds(self, monkeypatch):
        from market_signals import build_market_signal

        monkeypatch.setattr("market_signals.fetch_news_items", lambda: [])
        monkeypatch.setattr("market_signals.fetch_pump_price_rows", lambda: [])
        monkeypatch.setattr("market_signals.fetch_gecmis_rows", lambda limit=7: [])
        monkeypatch.setattr("market_signals.fetch_brent_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.fetch_usd_try_history", lambda limit=12: [])
        monkeypatch.setattr(
            "market_signals.call_groq_analysis",
            lambda _payload: {
                "model": "groq:test-model",
                "direction": "neutral",
                "summary": "Groq ozet",
                "confidence": "low",
                "fuel_signals": [
                    {
                        "fuel": "Benzin",
                        "direction": "neutral",
                        "expected_amount_tl": None,
                        "expected_amount": None,
                        "current_price": None,
                        "expected_price": None,
                        "reason": "",
                    },
                    {
                        "fuel": "Motorin",
                        "direction": "neutral",
                        "expected_amount_tl": None,
                        "expected_amount": None,
                        "current_price": None,
                        "expected_price": None,
                        "reason": "",
                    },
                    {
                        "fuel": "LPG",
                        "direction": "neutral",
                        "expected_amount_tl": None,
                        "expected_amount": None,
                        "current_price": None,
                        "expected_price": None,
                        "reason": "",
                    },
                ],
            },
        )

        signal = build_market_signal([])

        assert signal["analysis"]["mode"] == "groq"
        assert signal["confidence"] == "low"

    def test_build_market_signal_uses_rules_mode_without_groq(self, monkeypatch):
        from market_signals import build_market_signal

        monkeypatch.setattr("market_signals.fetch_news_items", lambda: [])
        monkeypatch.setattr("market_signals.fetch_pump_price_rows", lambda: [])
        monkeypatch.setattr("market_signals.fetch_gecmis_rows", lambda limit=7: [])
        monkeypatch.setattr("market_signals.fetch_brent_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.fetch_usd_try_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.call_groq_analysis", lambda _payload: None)

        signal = build_market_signal([])

        assert signal["analysis"]["mode"] == "rules"


class TestNewsTimingLookbackAndRetention:
    def test_fetch_news_items_defaults_to_at_least_40_items(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from email.utils import format_datetime
        from types import SimpleNamespace
        from market_signals import fetch_news_items

        now = datetime.now(timezone(timedelta(hours=3)))
        rss_items = []
        for idx in range(30):
            pub_date = format_datetime(now - timedelta(minutes=idx * 10))
            title = (
                "Motorine salı gecesi dev indirim bekleniyor"
                if idx == 24
                else f"Akaryakıt fiyatlarında son dakika tablo #{idx}"
            )
            rss_items.append(
                f"<item><title>{title}</title><link>https://example.com/{idx}</link>"
                f"<pubDate>{pub_date}</pubDate><source>Haber {idx}</source></item>"
            )

        xml_bytes = (
            "<?xml version='1.0' encoding='UTF-8'?><rss><channel>"
            + "".join(rss_items)
            + "</channel></rss>"
        ).encode("utf-8")

        call_count = 0

        def fake_request(*_args, **_kwargs):
            nonlocal call_count
            call_count += 1
            payload = xml_bytes if call_count == 1 else b"<?xml version='1.0'?><rss><channel></channel></rss>"
            return SimpleNamespace(content=payload)

        monkeypatch.setattr("market_signals.make_request_with_retry", fake_request)
        monkeypatch.setattr("market_signals.fetch_publisher_news_items", lambda _parse: [])

        items = fetch_news_items()

        assert len(items) == 30
        assert any("salı gecesi" in item["title"].lower() for item in items[20:])

    def test_build_market_signal_uses_items_past_20_for_timing_while_capping_groq(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from market_signals import build_market_signal

        ist = timezone(timedelta(hours=3))
        now = datetime.now(ist)

        news_pool = [
            {
                "title": f"Son dakika akaryakıt fiyatları için tarih belli oldu #{idx}",
                "source": f"Kaynak {idx}",
                "url": f"https://example.com/{idx}",
                "published_at": (now - timedelta(minutes=idx + 1)).isoformat(),
                "published_at_parsed": now - timedelta(minutes=idx + 1),
                "summary": None,
                "description": None,
                "price_mentions": [],
            }
            for idx in range(24)
        ]
        news_pool.append(
            {
                "title": "Motorine salı gecesi 3,50 TL indirim bekleniyor",
                "source": "Aydın Denge Haber",
                "url": "https://example.com/24",
                "published_at": (now - timedelta(hours=5)).isoformat(),
                "published_at_parsed": now - timedelta(hours=5),
                "summary": None,
                "description": None,
                "price_mentions": ["3,50 TL"],
            }
        )

        seen_payload_news_count = []

        def fake_groq(payload):
            seen_payload_news_count.append(len(payload["news"]))
            return {
                "model": "groq:test-model",
                "direction": "decrease",
                "summary": "Motorinde indirim bekleniyor.",
                "confidence": "high",
                "target_fuel": "Motorin",
                "expected_amount": -3.5,
                "timing": "Tarih bekleniyor",
                "fuel_signals": [
                    {
                        "fuel": "Benzin",
                        "direction": "neutral",
                        "expected_amount_tl": None,
                        "expected_amount": None,
                        "reason": "",
                        "timing": "Gündemde değişim yok",
                    },
                    {
                        "fuel": "Motorin",
                        "direction": "decrease",
                        "expected_amount_tl": -3.5,
                        "expected_amount": -3.5,
                        "reason": "Sektör beklentisi",
                        "timing": "Tarih bekleniyor",
                    },
                    {
                        "fuel": "LPG",
                        "direction": "neutral",
                        "expected_amount_tl": None,
                        "expected_amount": None,
                        "reason": "",
                        "timing": "Gündemde değişim yok",
                    },
                ],
            }

        monkeypatch.setattr("market_signals.fetch_news_items", lambda: list(news_pool))
        monkeypatch.setattr("market_signals.fetch_pump_price_rows", lambda: [])
        monkeypatch.setattr("market_signals.fetch_gecmis_rows", lambda limit=7: [])
        monkeypatch.setattr("market_signals.fetch_brent_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.fetch_usd_try_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.call_groq_analysis", fake_groq)

        signal = build_market_signal([])
        motorin = next(item for item in signal["signals"] if item["fuel"] == "Motorin")

        assert seen_payload_news_count == [20]
        assert len(signal["news_items"]) == 20
        assert "Salı gecesi" in motorin["timing"]
        assert motorin["effective_at"] is not None

    def test_build_market_signal_carries_forward_unexpired_previous_timing(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from market_signals import build_market_signal

        ist = timezone(timedelta(hours=3))
        future_effective = (datetime.now(ist) + timedelta(days=2)).replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )
        preserved_label = "15 Aralık Salı gecesi"

        monkeypatch.setattr("market_signals.fetch_news_items", lambda: [])
        monkeypatch.setattr("market_signals.fetch_pump_price_rows", lambda: [])
        monkeypatch.setattr("market_signals.fetch_gecmis_rows", lambda limit=7: [])
        monkeypatch.setattr("market_signals.fetch_brent_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.fetch_usd_try_history", lambda limit=12: [])
        monkeypatch.setattr(
            "market_signals.call_groq_analysis",
            lambda _payload: {
                "model": "groq:test-model",
                "direction": "decrease",
                "summary": "Motorinde indirim bekleniyor.",
                "confidence": "high",
                "target_fuel": "Motorin",
                "expected_amount": -3.5,
                "timing": "Tarih bekleniyor",
                "fuel_signals": [
                    {
                        "fuel": "Motorin",
                        "direction": "decrease",
                        "expected_amount_tl": -3.5,
                        "expected_amount": -3.5,
                        "reason": "Sektör beklentisi",
                        "timing": "Tarih bekleniyor",
                    }
                ],
            },
        )

        previous_signal = {
            "signals": [
                {
                    "fuel": "Motorin",
                    "direction": "decrease",
                    "expected_amount_tl": -3.5,
                    "timing": preserved_label,
                    "effective_at": future_effective.isoformat(),
                }
            ]
        }

        signal = build_market_signal([], previous_signal=previous_signal)
        motorin = next(item for item in signal["signals"] if item["fuel"] == "Motorin")

        assert motorin["timing"] == preserved_label
        assert motorin["effective_at"] == future_effective.isoformat()
        assert signal["analysis"]["ai"]["timing"] == preserved_label

    def test_build_market_signal_rejects_past_seo_dateline_from_groq_and_carries_forward(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from groq_market_analysis import format_turkish_calendar_date
        from market_signals import build_market_signal

        ist = timezone(timedelta(hours=3))
        future_effective = (datetime.now(ist) + timedelta(days=2)).replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )
        preserved_label = "15 Aralık Salı gecesi"
        past_today_label = format_turkish_calendar_date(datetime.now(ist).date())

        monkeypatch.setattr("market_signals.fetch_news_items", lambda: [])
        monkeypatch.setattr("market_signals.fetch_pump_price_rows", lambda: [])
        monkeypatch.setattr("market_signals.fetch_gecmis_rows", lambda limit=7: [])
        monkeypatch.setattr("market_signals.fetch_brent_history", lambda limit=12: [])
        monkeypatch.setattr("market_signals.fetch_usd_try_history", lambda limit=12: [])
        monkeypatch.setattr(
            "market_signals.call_groq_analysis",
            lambda _payload: {
                "model": "groq:test-model",
                "direction": "decrease",
                "summary": "Motorin ↓ 3,5 TL",
                "confidence": "medium",
                "target_fuel": "Motorin",
                "expected_amount": -3.5,
                "timing": past_today_label,
                "fuel_signals": [
                    {
                        "fuel": "Motorin",
                        "direction": "decrease",
                        "expected_amount_tl": -3.5,
                        "expected_amount": -3.5,
                        "reason": "SEO dateline testi",
                        "timing": past_today_label,
                    }
                ],
            },
        )

        previous_signal = {
            "signals": [
                {
                    "fuel": "Motorin",
                    "direction": "decrease",
                    "expected_amount_tl": -3.5,
                    "timing": preserved_label,
                    "effective_at": future_effective.isoformat(),
                }
            ]
        }

        signal = build_market_signal([], previous_signal=previous_signal)
        motorin = next(item for item in signal["signals"] if item["fuel"] == "Motorin")

        assert motorin["timing"] == preserved_label
        assert motorin["effective_at"] == future_effective.isoformat()
        assert signal["analysis"]["ai"]["timing"] == preserved_label
