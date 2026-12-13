"""Unit tests for groq_market_analysis helpers."""

from datetime import datetime, timedelta, timezone

import pytest

from groq_market_analysis import (
    NO_CHANGE_SUMMARY,
    PENDING_TIMING,
    aggregate_news_amount_extractions,
    build_fallback_signal_summary,
    build_mobile_fuel_signals,
    carry_forward_unresolved_timing,
    compute_bu_gece_effective_at,
    enrich_news_item,
    extract_price_amounts,
    format_timing_with_calendar_date,
    format_turkish_calendar_date,
    infer_timing_from_news_items,
    is_bu_gece_already_applied,
    parse_expected_amount_tl,
    parse_groq_fuel_signals,
    resolve_market_summary,
    strip_news_title_source_suffix,
    validate_groq_summary,
)
from market_signals import normalize_text

REAL_HEADLINES = [
    (
        "bu gece yarısından itibaren geçerli olmak üzere motorine 6,40 TL zam, "
        "benzine ise 96 kuruş indirim"
    ),
    ("benzine 96 kuruşluk indirim, motorine ise 6,40 liralık zam"),
    (
        "motorinin litre fiyatına 6 lira 40 kuruş zam… benzinde ise "
        "96 kuruşluk indirim"
    ),
]


def signals_by_fuel(extractions):
    return {
        (entry["fuel"], entry["direction"]): entry["signed_amount_tl"]
        for entry in extractions
    }


class TestRealHeadlineExtraction:
    @pytest.mark.parametrize("headline", REAL_HEADLINES)
    def test_benzin_and_motorin_amounts(self, headline):
        extracted = extract_price_amounts(headline, normalize_text)
        by_key = signals_by_fuel(extracted)

        assert by_key.get(("Benzin", "decrease")) == -0.96
        assert by_key.get(("Motorin", "increase")) == 6.4

    def test_fourth_headline_motorin_only(self):
        extracted = extract_price_amounts("motorine 6,75 TL zam", normalize_text)
        by_key = signals_by_fuel(extracted)

        assert by_key.get(("Motorin", "increase")) == 6.75


class TestAggregateNewsAmounts:
    def test_majority_when_sources_disagree(self):
        news_items = [
            {
                "title": "a",
                "extracted_amounts": [
                    {
                        "fuel": "Motorin",
                        "direction": "increase",
                        "amount_tl": 6.4,
                        "signed_amount_tl": 6.4,
                    }
                ],
            },
            {
                "title": "b",
                "extracted_amounts": [
                    {
                        "fuel": "Motorin",
                        "direction": "increase",
                        "amount_tl": 6.4,
                        "signed_amount_tl": 6.4,
                    }
                ],
            },
            {
                "title": "c",
                "extracted_amounts": [
                    {
                        "fuel": "Motorin",
                        "direction": "increase",
                        "amount_tl": 6.75,
                        "signed_amount_tl": 6.75,
                    }
                ],
            },
        ]
        aggregated, disagreed = aggregate_news_amount_extractions(news_items)

        motorin = next(item for item in aggregated if item["fuel"] == "Motorin")
        assert motorin["amount_tl"] == 6.4
        assert disagreed is True


class TestParseExpectedAmountTl:
    def test_parses_comma_decimal(self):
        assert parse_expected_amount_tl("1,49") == 1.49

    def test_invalid_returns_none(self):
        assert parse_expected_amount_tl("yaklaşık") is None


class TestParseGroqFuelSignals:
    def test_expected_price_computed_in_code(self):
        extractions = [
            {
                "fuel": "Motorin",
                "direction": "increase",
                "amount_tl": 1.49,
                "signed_amount_tl": 1.49,
            }
        ]
        parsed = {
            "signals": [
                {
                    "fuel": "Motorin",
                    "direction": "increase",
                    "expected_amount_tl": 1.49,
                    "reason": "Ekonomim",
                }
            ]
        }
        current = {"Benzin": 50.0, "Motorin": 92.01, "LPG": 30.0}
        signals = parse_groq_fuel_signals(parsed, current, extractions)
        motorin = next(s for s in signals if s["fuel"] == "Motorin")

        assert motorin["expected_amount_tl"] == 1.49
        assert motorin["expected_price"] == 93.5

    def test_groq_null_uses_unique_extraction(self):
        extractions = [
            {
                "fuel": "Motorin",
                "direction": "increase",
                "amount_tl": 6.4,
                "signed_amount_tl": 6.4,
            }
        ]
        parsed = {
            "signals": [
                {
                    "fuel": "Motorin",
                    "direction": "increase",
                    "expected_amount_tl": None,
                    "reason": "haber",
                }
            ]
        }
        signals = parse_groq_fuel_signals(
            parsed,
            {"Benzin": 1.0, "Motorin": 2.0, "LPG": 3.0},
            extractions,
        )
        motorin = next(s for s in signals if s["fuel"] == "Motorin")

        assert motorin["expected_amount_tl"] == 6.4


class TestGroqSummaryValidation:
    @pytest.fixture
    def mixed_signals(self):
        return [
            {
                "fuel": "Motorin",
                "direction": "increase",
                "expected_amount_tl": 6.4,
            },
            {
                "fuel": "Benzin",
                "direction": "decrease",
                "expected_amount_tl": -0.96,
            },
            {"fuel": "LPG", "direction": "neutral", "expected_amount_tl": None},
        ]

    def test_valid_groq_summary_accepted(self, mixed_signals):
        groq = "Motorin ↑ 6,40 TL; Benzin ↓ 0,96 TL"

        assert validate_groq_summary(groq, mixed_signals) is True
        assert resolve_market_summary(groq, mixed_signals) == groq

    def test_too_long_summary_uses_fallback(self, mixed_signals):
        groq = "Motorin ↑ 6,40 TL; Benzin ↓ 0,96 TL " + ("x" * 200)

        assert validate_groq_summary(groq, mixed_signals) is False
        assert (
            resolve_market_summary(groq, mixed_signals)
            == "Motorin ↑ 6,40 TL; Benzin ↓ 0,96 TL"
        )

    def test_contradicting_direction_uses_fallback(self, mixed_signals):
        groq = "Motorin ↓ 6,40 TL; Benzin ↓ 0,96 TL"

        assert validate_groq_summary(groq, mixed_signals) is False
        assert "Motorin ↑" in resolve_market_summary(groq, mixed_signals)

    def test_contradicting_amount_uses_fallback(self, mixed_signals):
        groq = "Motorin ↑ 6,75 TL; Benzin ↓ 0,96 TL"

        assert validate_groq_summary(groq, mixed_signals) is False
        assert "6,40 TL" in resolve_market_summary(groq, mixed_signals)

    def test_no_change_summary(self):
        neutral = [
            {"fuel": "Motorin", "direction": "neutral", "expected_amount_tl": None},
            {"fuel": "Benzin", "direction": "neutral", "expected_amount_tl": None},
            {"fuel": "LPG", "direction": "neutral", "expected_amount_tl": None},
        ]

        assert validate_groq_summary(NO_CHANGE_SUMMARY, neutral) is True
        assert build_fallback_signal_summary(neutral) == NO_CHANGE_SUMMARY


class TestStripNewsTitleSourceSuffix:
    def test_strips_trailing_source(self):
        assert strip_news_title_source_suffix("Motorine zam - Habertürk") == "Motorine zam"


IST = timezone(timedelta(hours=3))


class TestBuGeceEffectiveAt:
    def test_evening_reference_targets_next_midnight(self):
        ref = datetime(2026, 10, 9, 20, 0, tzinfo=IST)
        effective = compute_bu_gece_effective_at(ref, timing="Bu gece yarısı")

        assert effective == datetime(2026, 10, 10, 0, 0, tzinfo=IST)

    def test_daytime_morning_reference_targets_tonight_midnight(self):
        ref = datetime(2026, 12, 10, 11, 27, tzinfo=IST)
        effective = compute_bu_gece_effective_at(ref, timing="bu gece")

        assert effective == datetime(2026, 12, 11, 0, 0, tzinfo=IST)

    def test_pre_dawn_reference_targets_current_day_midnight(self):
        ref = datetime(2026, 12, 10, 2, 15, tzinfo=IST)
        effective = compute_bu_gece_effective_at(ref, timing="Bu gece yarısı")

        assert effective == datetime(2026, 12, 10, 0, 0, tzinfo=IST)

    def test_naive_reference_defaults_to_istanbul_tz(self):
        ref = datetime(2026, 12, 10, 11, 27)
        effective = compute_bu_gece_effective_at(ref, timing="Bu gece yarısı")

        assert effective == datetime(2026, 12, 11, 0, 0, tzinfo=IST)

    def test_build_mobile_signal_includes_effective_at(self):
        parsed = [
            {
                "fuel": "Motorin",
                "direction": "increase",
                "expected_amount": 6.4,
                "expected_amount_tl": 6.4,
                "timing": "Bu gece yarısı",
            }
        ]
        ref = datetime(2026, 10, 9, 20, 0, tzinfo=IST)
        mobile = build_mobile_fuel_signals(parsed, "high", 90, timing="Bu gece yarısı", reference_time=ref)
        motorin = next(item for item in mobile if item["fuel"] == "Motorin")

        assert motorin["expected_amount_tl"] == 6.4
        assert motorin["effective_at"] == datetime(2026, 10, 10, 0, 0, tzinfo=IST).isoformat()

    def test_next_morning_with_yesterday_news_keeps_past_midnight(self):
        parsed = [
            {
                "fuel": "Benzin",
                "direction": "increase",
                "expected_amount": 2.1,
                "expected_amount_tl": 2.1,
                "timing": "Bu gece yarısı",
            }
        ]
        news_items = [
            {
                "title": "Benzine 2,10 TL zam geliyor! Bu gece yarısı geçerli olacak",
                "published_at_parsed": datetime(2026, 12, 10, 11, 22, tzinfo=IST),
            }
        ]
        next_morning = datetime(2026, 12, 11, 9, 0, tzinfo=IST)
        mobile = build_mobile_fuel_signals(
            parsed,
            "high",
            90,
            timing="Bu gece yarısı",
            reference_time=next_morning,
            news_items=news_items,
        )
        benzin = next(item for item in mobile if item["fuel"] == "Benzin")

        assert benzin["effective_at"] == datetime(2026, 12, 11, 0, 0, tzinfo=IST).isoformat()

    def test_weekday_timing_resolves_target_midnight(self):
        sunday_ref = datetime(2026, 12, 13, 17, 30, tzinfo=IST)
        # "Salı gecesi" on Sunday 13 Dec -> Tuesday 15 Dec night turning Wednesday 16 Dec 00:00
        assert compute_bu_gece_effective_at(sunday_ref, timing="Salı gecesi") == datetime(2026, 12, 16, 0, 0, tzinfo=IST)
        # "15 Aralık Salı" without "gece" -> Tuesday 15 Dec 00:00
        assert compute_bu_gece_effective_at(sunday_ref, timing="15 Aralık Salı") == datetime(2026, 12, 15, 0, 0, tzinfo=IST)
        # "Yarından itibaren" -> Monday 14 Dec 00:00
        assert compute_bu_gece_effective_at(sunday_ref, timing="Yarından itibaren") == datetime(2026, 12, 14, 0, 0, tzinfo=IST)

    def test_per_fuel_timing_preserved_in_parse_and_mobile_signals(self):
        parsed = parse_groq_fuel_signals(
            {
                "signals": [
                    {
                        "fuel": "Motorin",
                        "direction": "decrease",
                        "expected_amount_tl": 3.5,
                        "timing": "Salı gecesi",
                        "reason": "Sektör kaynakları",
                    }
                ]
            },
            {"Benzin": 76.57, "Motorin": 87.7, "LPG": 47.08},
            [
                {
                    "fuel": "Motorin",
                    "signed_amount_tl": -3.5,
                    "source": "Aydın Denge Haber",
                }
            ],
        )
        ref = datetime(2026, 12, 13, 17, 30, tzinfo=IST)
        mobile = build_mobile_fuel_signals(parsed, "high", 90, timing="Bu gece yarısı", reference_time=ref)
        motorin = next(item for item in mobile if item["fuel"] == "Motorin")

        assert motorin["timing"] == "15 Aralık Salı gecesi"
        assert motorin["effective_at"] == datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()


class TestFullCalendarTimingFormatting:
    def test_formats_all_relative_timings_to_full_calendar_dates(self):
        sunday_ref = datetime(2026, 12, 13, 18, 30, tzinfo=IST)

        assert format_turkish_calendar_date(sunday_ref.date()) == "13 Aralık Pazar"
        assert format_timing_with_calendar_date(sunday_ref, "Bu gece yarısı") == "14 Aralık Pazartesi 00:01"
        assert format_timing_with_calendar_date(sunday_ref, "Salı gecesi") == "15 Aralık Salı gecesi"
        assert format_timing_with_calendar_date(sunday_ref, "Yarından itibaren") == "14 Aralık Pazartesi"
        assert format_timing_with_calendar_date(sunday_ref, "15 Aralık") == "15 Aralık Salı"
        assert format_timing_with_calendar_date(sunday_ref, "Yakında") == PENDING_TIMING
        assert format_timing_with_calendar_date(sunday_ref, "Gündemde değişim yok") == "Gündemde değişim yok"

    def test_vague_yakinda_uses_unambiguous_news_weekday_and_skips_seo_dates(self):
        sunday_ref = datetime(2026, 12, 13, 18, 30, tzinfo=IST)
        news_items = [
            {
                "title": "Motorine 3,5 TL'yi aşan indirim bekleniyor!",
                "published_at_parsed": datetime(2026, 12, 13, 17, 30, tzinfo=IST),
                "age_hours": 1.0,
                "bu_gece_already_applied": False,
            },
            {
                "title": "Akaryakıtta tabela değişiyor motorine indirim geliyor: 12 Aralık 2026 benzin, motorin, LPG litresi ne kadar?",
                "published_at_parsed": datetime(2026, 12, 13, 14, 30, tzinfo=IST),
                "age_hours": 4.0,
                "bu_gece_already_applied": False,
            },
            {
                "title": "Depo dolduracaklar dikkat! Akaryakıtta gözler salı gecesine çevrildi",
                "published_at_parsed": datetime(2026, 12, 13, 15, 0, tzinfo=IST),
                "age_hours": 3.5,
                "bu_gece_already_applied": False,
            },
            {
                "title": "Samsun pazar payı arttı ama indirim var mı?",
                "published_at_parsed": datetime(2026, 12, 13, 16, 0, tzinfo=IST),
                "age_hours": 2.5,
                "bu_gece_already_applied": False,
            },
        ]
        parsed = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount": -3.5,
                "expected_amount_tl": -3.5,
                "timing": "Yakında",
            }
        ]
        mobile = build_mobile_fuel_signals(
            parsed,
            "high",
            90,
            timing="Yakında",
            reference_time=sunday_ref,
            news_items=news_items,
        )
        motorin = next(item for item in mobile if item["fuel"] == "Motorin")

        assert motorin["timing"] == "15 Aralık Salı gecesi"
        assert motorin["effective_at"] == datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()

    def test_conflicting_or_missing_news_dates_never_guess_and_use_pending_timing(self):
        sunday_ref = datetime(2026, 12, 13, 18, 30, tzinfo=IST)
        conflicting_news = [
            {
                "title": "Motorine indirim için salı gecesi bekleniyor",
                "published_at_parsed": sunday_ref,
                "bu_gece_already_applied": False,
            },
            {
                "title": "Motorine çarşamba gününden itibaren indirim iddiası",
                "published_at_parsed": sunday_ref,
                "bu_gece_already_applied": False,
            },
        ]
        assert infer_timing_from_news_items("Motorin", conflicting_news, sunday_ref) is None

        parsed = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount": -3.5,
                "expected_amount_tl": -3.5,
                "timing": "Yakında",
            }
        ]
        mobile = build_mobile_fuel_signals(
            parsed,
            "high",
            90,
            timing="Yakında",
            reference_time=sunday_ref,
            news_items=conflicting_news,
        )
        motorin = next(item for item in mobile if item["fuel"] == "Motorin")

        assert motorin["timing"] == PENDING_TIMING
        assert motorin["effective_at"] is None

    def test_connecting_night_resolves_full_date(self):
        sunday_ref = datetime(2026, 12, 13, 18, 30, tzinfo=IST)
        news = [
            {
                "title": "Motorine Salı'yı Çarşamba'ya bağlayan gece indirim bekleniyor",
                "published_at_parsed": sunday_ref,
                "bu_gece_already_applied": False,
            }
        ]
        inferred = infer_timing_from_news_items("Motorin", news, sunday_ref)

        assert inferred == ("15 Aralık Salı gecesi", datetime(2026, 12, 16, 0, 0, tzinfo=IST))


class TestEnrichBuGeceAging:
    def test_bu_gece_before_midnight_not_marked_applied(self):
        now = datetime(2026, 10, 9, 23, 0, tzinfo=IST)
        published = datetime(2026, 10, 9, 18, 0, tzinfo=IST)
        item = {
            "title": "Bu gece motorine zam",
            "published_at_parsed": published,
        }
        enriched = enrich_news_item(item, now, normalize_text)

        assert enriched["bu_gece_already_applied"] is False

    def test_bu_gece_after_midnight_marked_applied(self):
        now = datetime(2026, 10, 10, 8, 0, tzinfo=IST)
        published = datetime(2026, 10, 9, 18, 0, tzinfo=IST)
        title = "Bu gece motorine zam"

        assert is_bu_gece_already_applied(normalize_text(title), published, now) is True


class TestCarryForwardUnresolvedTiming:
    def test_retains_unexpired_explicit_timing_when_current_is_pending(self):
        ref = datetime(2026, 12, 13, 21, 40, tzinfo=IST)
        effective_iso = datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
        current = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": PENDING_TIMING,
                "effective_at": None,
            }
        ]
        previous = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": effective_iso,
            }
        ]

        result = carry_forward_unresolved_timing(current, previous, ref)

        assert result[0]["timing"] == "15 Aralık Salı gecesi"
        assert result[0]["effective_at"] == effective_iso

    def test_keeps_fresh_explicit_timing_instead_of_overwriting(self):
        ref = datetime(2026, 12, 14, 10, 0, tzinfo=IST)
        new_effective = datetime(2026, 12, 17, 0, 0, tzinfo=IST).isoformat()
        old_effective = datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
        current = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": "16 Aralık Çarşamba gecesi",
                "effective_at": new_effective,
            }
        ]
        previous = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": old_effective,
            }
        ]

        result = carry_forward_unresolved_timing(current, previous, ref)

        assert result[0]["timing"] == "16 Aralık Çarşamba gecesi"
        assert result[0]["effective_at"] == new_effective

    def test_drops_expired_previous_timing(self):
        ref = datetime(2026, 12, 16, 0, 5, tzinfo=IST)
        expired_effective = datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
        current = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": PENDING_TIMING,
                "effective_at": None,
            }
        ]
        previous = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": expired_effective,
            }
        ]

        result = carry_forward_unresolved_timing(current, previous, ref)

        assert result[0]["timing"] == PENDING_TIMING
        assert result[0]["effective_at"] is None

    def test_ignores_direction_flip_or_large_amount_jump(self):
        ref = datetime(2026, 12, 13, 21, 40, tzinfo=IST)
        effective_iso = datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
        previous = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -0.8,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": effective_iso,
            },
            {
                "fuel": "Benzin",
                "direction": "increase",
                "expected_amount_tl": 2.0,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": effective_iso,
            },
        ]
        current = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -4.0,
                "timing": PENDING_TIMING,
                "effective_at": None,
            },
            {
                "fuel": "Benzin",
                "direction": "decrease",
                "expected_amount_tl": -2.0,
                "timing": PENDING_TIMING,
                "effective_at": None,
            },
        ]

        result = carry_forward_unresolved_timing(current, previous, ref)

        assert result[0]["timing"] == PENDING_TIMING
        assert result[1]["timing"] == PENDING_TIMING

    def test_allows_minor_revision_in_expected_amount(self):
        ref = datetime(2026, 12, 13, 21, 40, tzinfo=IST)
        effective_iso = datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
        current = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.8,
                "timing": PENDING_TIMING,
                "effective_at": None,
            }
        ]
        previous = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount_tl": -3.5,
                "timing": "15 Aralık Salı gecesi",
                "effective_at": effective_iso,
            }
        ]

        result = carry_forward_unresolved_timing(current, previous, ref)

        assert result[0]["timing"] == "15 Aralık Salı gecesi"
        assert result[0]["effective_at"] == effective_iso

    def test_rejects_past_seo_article_dateline_and_falls_back_to_news_timing(self):
        evening_ref = datetime(2026, 12, 13, 22, 0, tzinfo=IST)
        news_items = [
            {
                "title": "Motorine 3,5 TL'yi aşan indirim geliyor 13 Aralık İstanbul güncel fiyatlar",
                "published_at": evening_ref.isoformat(),
                "published_at_parsed": evening_ref,
                "bu_gece_already_applied": False,
            },
            {
                "title": "Depo dolduracaklar dikkat! Akaryakıtta gözler salı gecesine çevrildi",
                "published_at": datetime(2026, 12, 13, 15, 0, tzinfo=IST).isoformat(),
                "published_at_parsed": datetime(2026, 12, 13, 15, 0, tzinfo=IST),
                "bu_gece_already_applied": False,
            },
        ]
        parsed = [
            {
                "fuel": "Motorin",
                "direction": "decrease",
                "expected_amount": -3.5,
                "expected_amount_tl": -3.5,
                "timing": "13 Aralık Pazar",
            }
        ]
        mobile = build_mobile_fuel_signals(
            parsed,
            "medium",
            85,
            timing="13 Aralık Pazar",
            reference_time=evening_ref,
            news_items=news_items,
        )
        motorin = next(item for item in mobile if item["fuel"] == "Motorin")

        assert motorin["timing"] == "15 Aralık Salı gecesi"
        assert motorin["effective_at"] == datetime(2026, 12, 16, 0, 0, tzinfo=IST).isoformat()
