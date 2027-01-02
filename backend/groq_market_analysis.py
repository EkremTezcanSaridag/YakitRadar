"""Groq market analysis helpers: news prep, context, signal parsing, summaries."""

import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

ISTANBUL_TZ = timezone(timedelta(hours=3))
BU_GECE_MORNING_CUTOFF_HOUR = 6

TURKISH_MONTHS = {
    "ocak": 1,
    "subat": 2,
    "mart": 3,
    "nisan": 4,
    "mayis": 5,
    "haziran": 6,
    "temmuz": 7,
    "agustos": 8,
    "eylul": 9,
    "ekim": 10,
    "kasim": 11,
    "aralik": 12,
}

TURKISH_MONTH_NAMES = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}

TURKISH_WEEKDAYS = {
    "pazartesi": 0,
    "sali": 1,
    "carsamba": 2,
    "persembe": 3,
    "cuma": 4,
    "cumartesi": 5,
    "pazar": 6,
}

TURKISH_WEEKDAY_NAMES = {
    0: "Pazartesi",
    1: "Salı",
    2: "Çarşamba",
    3: "Perşembe",
    4: "Cuma",
    5: "Cumartesi",
    6: "Pazar",
}

RE_TURKISH_MONTH_DATE = re.compile(
    r"\b(?P<day>\d{1,2})\s+(?P<month>ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)\b"
)
RE_TURKISH_WEEKDAY = re.compile(
    r"\b(?P<weekday>pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)\b"
)
RE_EXPLICIT_CHANGE_DATE = re.compile(
    r"\b(?P<day>\d{1,2})\s+(?P<month>ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik)"
    r"(?:\s+(?:pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar))?"
    r"(?:\s*['’]?\s*(?:dan|den|tan|ten|ndan|nden|da|de|ta|te))?"
    r"\s+(?P<modifier>gece\w*|gunu\w*|itibaren|itibariyl[ae]|gecerli|tarihinden)\b"
)
RE_CONNECTING_NIGHT = re.compile(
    r"\b(?P<weekday>pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)"
    r"(?:['’]?(?:yi|yu|ye|ya)|(?:\s+gunu\w*))\s+"
    r"(?:pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)(?:['’]?(?:ye|ya|yi|yu))\s+baglayan\s+gece\w*\b"
)
RE_EXPLICIT_WEEKDAY_CHANGE = re.compile(
    r"\b(?P<weekday>pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)"
    r"(?:['’]?(?:ye|ya|yi|yu|dan|den|tan|ten|ndan|nden))?"
    r"\s+(?P<modifier>gece\w*|sabah\w*|aksam\w*|gunu\w*|itibaren|itibariyl[ae]|gecerli)\b"
)
RE_EXPLICIT_YARIN_CHANGE = re.compile(
    r"\byarin(?:['’]?(?:dan|den))?\s+(?P<modifier>gece\w*|itibaren|itibariyl[ae]|gecerli|sabah\w*)\b"
)

ALLOWED_SIGNAL_FUELS = frozenset({"Benzin", "Motorin", "LPG"})
FUEL_FIELD_MAP = {
    "Benzin": "benzin_95",
    "Motorin": "motorin",
    "LPG": "lpg",
}
DEFAULT_TIMING = "Gündemde değişim yok"
PENDING_TIMING = "Tarih bekleniyor"
TIMING_MIDNIGHT_DISPLAY = "00:01"
VAGUE_TIMING_MARKERS = (
    "yakinda",
    "belirsiz",
    "net degil",
    "belli degil",
    "tarih bekleniyor",
    "hafta ici",
    "onumuzdeki gunlerde",
)
TIMING_NEWS_MAX_AGE_HOURS = 18
DEFAULT_CONFIDENCE = "low"
NEWS_TITLE_SOURCE_SUFFIX = re.compile(r"\s+[-–—]\s+.+$")
BU_GECE_KEYWORDS = ("bu gece", "bu gece yarisi", "bu gece yarısı")
MAX_EXTRACTED_AMOUNT_TL = 10.0
DIRECTION_WINDOW_CHARS = 90

FUEL_STEM_PATTERN = re.compile(
    r"\b(?P<stem>benzin|motorin|mazot|otogaz|lpg)\w*\b",
    re.IGNORECASE,
)

FUEL_STEM_TO_NAME = {
    "benzin": "Benzin",
    "motorin": "Motorin",
    "mazot": "Motorin",
    "otogaz": "LPG",
    "lpg": "LPG",
}

SOURCE_DISAGREEMENT_NOTE = "kaynaklar arasında fark var"
MAX_GROQ_SUMMARY_CHARS = 160
NO_CHANGE_SUMMARY = "Değişiklik beklenmiyor."
SUMMARY_ARROW_UP = "↑"
SUMMARY_ARROW_DOWN = "↓"

INCREASE_HINTS = (
    "zam",
    "artis",
    "artış",
    "yuksel",
    "yüksel",
    "zamlandi",
    "zamlandı",
    "yukari",
    "yukarı",
    "artacak",
    "yukselecek",
    "yükseliş",
    "yukselis",
)

DECREASE_HINTS = (
    "indirim",
    "dusus",
    "düşüş",
    "dus",
    "düş",
    "gerile",
    "asagi",
    "aşağı",
    "azal",
    "azalis",
    "azalış",
)

TURKISH_NUMBER_WORDS = {
    "bir": 1,
    "iki": 2,
    "uc": 3,
    "dort": 4,
    "bes": 5,
    "alti": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9,
    "on": 10,
}

TURKISH_KURUS_WORDS = {
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kirk": 40,
    "elli": 50,
    "altmis": 60,
    "yetmis": 70,
    "seksen": 80,
    "doksan": 90,
}

RE_NUMERIC_TL = re.compile(
    r"(?:litre\s+basina\s+)?(?P<num>\d{1,2}(?:[.,]\d{1,2})?)\s*(?:tl|₺|lira(?:lik|luk|lık|lığı)?)",
    re.IGNORECASE,
)
RE_LIRA_KURUS_WRITTEN = re.compile(
    r"(?P<lira_word>bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|\d{1,2})\s+lira\s+"
    r"(?P<kurus_word>elli|on|yirmi|otuz|kirk|altmis|yetmis|seksen|doksan|bes|alti|yedi|sekiz|dokuz|\d{1,2})\s+kurus(?:luk|lugü|lüğü)?",
    re.IGNORECASE,
)
RE_LIRA_KURUS = re.compile(
    r"(?P<lira>\d{1,2})\s+(?:lira|tl)\s+(?P<kurus>\d{1,2})\s+kurus(?:luk|lugu|lugü|lüğü)?",
    re.IGNORECASE,
)
RE_CUMULATIVE_AMOUNT = re.compile(
    r"\b(?:"
    r"(?:\d+|iki|uc|dort|bes|alti|yedi)\s+gunde"
    r"|son\s+(?:\d+|iki|uc|dort|bes|bir)\s+(?:gunde|haftada|ayda)"
    r"|toplam(?:da)?"
    r"|cifte\s+indirim(?:le|de)?\s+toplam"
    r")\b",
    re.IGNORECASE,
)
AMOUNT_ALREADY_APPLIED_MARKERS = (
    "geldi",
    "yansidi",
    "degisti",
    "uygulandi",
    "yapildi",
    "gerceklesti",
    "yururluge girdi",
    "sonrasi",
    "zamlandi",
    "ucuzladi",
    "indirime gitti",
)
AMOUNT_RETROSPECTIVE_WINDOW_MARKERS = (
    "ucuzlayan",
    "zamlanan",
    "yapilan indirim",
    "yapilan zam",
    "indirimle",
    "indirimlerle",
    "zamla",
    "zamlarla",
    "sonrasinda",
    "ardindan",
    "gectigimiz gunlerde",
    "yururluge giren",
    "yururluge girmisti",
    "kesinlesmisti",
)
AMOUNT_FUTURE_MARKERS = (
    "geliyor",
    "gelecek",
    "bekleniyor",
    "beklentisi",
    "ongoruluyor",
    "gundemde",
    "yansiyacak",
    "degisecek",
    "yapilacak",
    "uygulanacak",
    "yururluge girecek",
    "yolda",
    "bu gece",
    "yarindan",
    "yarin",
    "itibaren",
    "gecerli",
    "daha indirim",
    "daha zam",
    "ikinci indirim",
    "ikinci zam",
    "yeni indirim",
    "yeni zam",
)
RE_KURUS_ONLY = re.compile(
    r"(?P<kurus>\d{1,2})\s+kurus(?:luk|lugü|lüğü)?",
    re.IGNORECASE,
)
RE_BIR_BUCUK_LIRA = re.compile(r"\bbir\s+bucuk\s+lira(?:lik)?\b", re.IGNORECASE)
RE_WRITTEN_LIRA = re.compile(
    r"\b(?P<word>bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on)(?:\s+bucuk)?\s+lira(?:lik)?\b",
    re.IGNORECASE,
)
RE_WRITTEN_LIRA_KURUS = re.compile(
    r"\b(?P<lira_word>bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on)\s+lira\s+"
    r"(?P<kurus_word>elli|on|yirmi|otuz|kirk|altmis|yetmis|seksen|doksan|bes|alti|yedi|sekiz|dokuz|\d{1,2})\s+kurus\b",
    re.IGNORECASE,
)


def normalize_extraction_text(value: str) -> str:
    replacements = {
        "İ": "i",
        "I": "i",
        "ı": "i",
        "Ş": "s",
        "ş": "s",
        "Ğ": "g",
        "ğ": "g",
        "Ü": "u",
        "ü": "u",
        "Ö": "o",
        "ö": "o",
        "Ç": "c",
        "ç": "c",
    }
    normalized = str(value or "")

    for source, target in replacements.items():
        normalized = normalized.replace(source, target)

    return normalized.lower().replace("\u0307", "")


def parse_numeric_token(token: str) -> float | None:
    if not token:
        return None

    try:
        return float(token.replace(",", "."))
    except ValueError:
        return None


def word_to_number(word: str) -> int | None:
    return TURKISH_NUMBER_WORDS.get(normalize_extraction_text(word))


def kurus_word_to_int(word: str) -> int | None:
    normalized = normalize_extraction_text(word)

    if normalized.isdigit():
        return int(normalized)

    return TURKISH_KURUS_WORDS.get(normalized) or TURKISH_NUMBER_WORDS.get(normalized)


def within_amount_limit(amount: float) -> bool:
    return abs(amount) <= MAX_EXTRACTED_AMOUNT_TL and amount != 0


def iter_fuel_mentions(normalized_text: str) -> list[tuple[int, str]]:
    mentions = []

    for match in FUEL_STEM_PATTERN.finditer(normalized_text):
        stem = normalize_extraction_text(match.group("stem"))
        fuel = FUEL_STEM_TO_NAME.get(stem)

        if fuel:
            mentions.append((match.start(), fuel))

    return mentions


def find_fuel_near(normalized_text: str, position: int) -> str | None:
    best_fuel = None
    best_distance = None

    for index, fuel in iter_fuel_mentions(normalized_text):
        distance = abs(index - position)

        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_fuel = fuel

    return best_fuel


def is_decimal_comma(normalized_text: str, comma_index: int) -> bool:
    if comma_index < 0 or comma_index >= len(normalized_text):
        return False

    if normalized_text[comma_index] != ",":
        return False

    left = normalized_text[max(0, comma_index - 3) : comma_index]
    right = normalized_text[comma_index + 1 : comma_index + 4]

    return bool(re.search(r"\d$", left)) and bool(re.search(r"^\d", right))


def _list_comma_left(normalized_text: str, start: int) -> int:
    pos = start

    while pos > 0:
        comma_index = normalized_text.rfind(",", 0, pos)

        if comma_index < 0:
            return -1

        if is_decimal_comma(normalized_text, comma_index):
            pos = comma_index
            continue

        return comma_index

    return -1


def _list_comma_right(normalized_text: str, end: int) -> int:
    pos = end

    while pos < len(normalized_text):
        comma_index = normalized_text.find(",", pos)

        if comma_index < 0:
            return -1

        if is_decimal_comma(normalized_text, comma_index):
            pos = comma_index + 1
            continue

        return comma_index

    return -1


def local_clause_window(normalized_text: str, start: int, end: int) -> tuple[int, int]:
    sentence_left = normalized_text.rfind(". ", 0, start)
    clause_start = sentence_left + 2 if sentence_left >= 0 else 0

    comma_left = _list_comma_left(normalized_text, start)

    if comma_left >= 0 and comma_left + 1 > clause_start:
        clause_start = comma_left + 1

    ise_left = normalized_text.rfind(" ise ", clause_start, start)

    if ise_left >= 0:
        clause_start = max(clause_start, ise_left + len(" ise "))

    comma_right = _list_comma_right(normalized_text, end)
    ise_right = normalized_text.find(" ise ", end)
    right_candidates = [value for value in (comma_right, ise_right) if value != -1]
    clause_end = min(right_candidates) if right_candidates else len(normalized_text)

    sentence_right = normalized_text.find(". ", end)

    if sentence_right != -1 and sentence_right < clause_end:
        clause_end = sentence_right

    return clause_start, clause_end


def list_segment_bounds(normalized_text: str, position: int) -> tuple[int, int]:
    sentence_start = normalized_text.rfind(". ", 0, position)
    seg_start = sentence_start + 2 if sentence_start >= 0 else 0
    sentence_end = normalized_text.find(". ", position)
    seg_limit = sentence_end if sentence_end != -1 else len(normalized_text)

    for index in range(seg_start, seg_limit):
        char = normalized_text[index]

        if char != "," or is_decimal_comma(normalized_text, index):
            continue

        if index >= position:
            return seg_start, index

        seg_start = index + 1

    return seg_start, seg_limit


def find_fuel_for_amount(normalized_text: str, start: int, end: int) -> tuple[str | None, int | None]:
    seg_start, seg_end = list_segment_bounds(normalized_text, start)
    segment_mentions = [
        (index, fuel)
        for index, fuel in iter_fuel_mentions(normalized_text)
        if seg_start <= index < seg_end
    ]

    before = [mention for mention in segment_mentions if mention[0] <= start]

    if before:
        index, fuel = before[-1]
        return fuel, index

    clause_start, clause_end = local_clause_window(normalized_text, start, end)
    clause_mentions = [
        (index, fuel)
        for index, fuel in iter_fuel_mentions(normalized_text)
        if clause_start <= index < clause_end
    ]

    before = [mention for mention in clause_mentions if mention[0] <= start]

    if before:
        index, fuel = before[-1]
        return fuel, index

    after = [mention for mention in clause_mentions if mention[0] >= start]

    if after:
        index, fuel = after[0]
        return fuel, index

    fuel = find_fuel_near(normalized_text, start)
    position = find_fuel_position_near(normalized_text, start)

    return fuel, position


def find_fuel_position_near(normalized_text: str, position: int) -> int | None:
    best_position = None
    best_distance = None

    for index, _fuel in iter_fuel_mentions(normalized_text):
        distance = abs(index - position)

        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_position = index

    return best_position


def find_direction_near(
    normalized_text: str,
    start: int,
    end: int,
    fuel_position: int | None = None,
) -> str:
    anchor = fuel_position if fuel_position is not None else start
    window_start = max(0, anchor - DIRECTION_WINDOW_CHARS)
    window_end = min(len(normalized_text), end + DIRECTION_WINDOW_CHARS)
    window = normalized_text[window_start:window_end]
    immediate_after = normalized_text[end : min(len(normalized_text), end + 28)]
    immediate_before = normalized_text[max(0, start - 28) : start]

    if any(hint in immediate_after for hint in INCREASE_HINTS) and not any(
        hint in immediate_after for hint in DECREASE_HINTS
    ):
        return "increase"

    if any(hint in immediate_after for hint in DECREASE_HINTS) and not any(
        hint in immediate_after for hint in INCREASE_HINTS
    ):
        return "decrease"

    if any(hint in immediate_before for hint in INCREASE_HINTS) and not any(
        hint in immediate_before for hint in DECREASE_HINTS
    ):
        return "increase"

    if any(hint in immediate_before for hint in DECREASE_HINTS) and not any(
        hint in immediate_before for hint in INCREASE_HINTS
    ):
        return "decrease"

    def hint_distance(hint: str) -> int | None:
        index = window.find(hint)

        if index < 0:
            return None

        return abs((window_start + index) - start)

    increase_distances = [dist for hint in INCREASE_HINTS for dist in [hint_distance(hint)] if dist is not None]
    decrease_distances = [dist for hint in DECREASE_HINTS for dist in [hint_distance(hint)] if dist is not None]

    if increase_distances and decrease_distances:
        nearest_increase = min(increase_distances)
        nearest_decrease = min(decrease_distances)

        if nearest_increase < nearest_decrease:
            return "increase"

        if nearest_decrease < nearest_increase:
            return "decrease"

        return "neutral"

    if increase_distances:
        return "increase"

    if decrease_distances:
        return "decrease"

    return "neutral"


def signed_amount_tl(amount_tl: float, direction: str) -> float | None:
    if direction == "increase":
        return round(abs(amount_tl), 2)

    if direction == "decrease":
        return round(-abs(amount_tl), 2)

    return None


def _sentence_bounds(normalized_text: str, start: int, end: int) -> tuple[int, int]:
    sent_start = 0
    for sep in (". ", "!", "?", "\n"):
        idx = normalized_text.rfind(sep, 0, start)
        if idx >= 0:
            sent_start = max(sent_start, idx + len(sep))

    sent_end = len(normalized_text)
    for sep in (". ", "!", "?", "\n"):
        idx = normalized_text.find(sep, end)
        if idx >= 0:
            sent_end = min(sent_end, idx)

    return sent_start, sent_end


def _subclause_bounds(normalized_text: str, start: int, end: int) -> tuple[int, int]:
    sent_start, sent_end = _sentence_bounds(normalized_text, start, end)
    sub_start = sent_start
    for sep in (":", ";", " — ", " - "):
        idx = normalized_text.rfind(sep, sent_start, start)
        if idx >= 0:
            sub_start = max(sub_start, idx + len(sep))

    comma_left = _list_comma_left(normalized_text, start)
    if comma_left >= sent_start:
        sub_start = max(sub_start, comma_left + 1)

    sub_end = sent_end
    for sep in (":", ";", " — ", " - "):
        idx = normalized_text.find(sep, end, sent_end)
        if idx >= 0:
            sub_end = min(sub_end, idx)

    comma_right = _list_comma_right(normalized_text, end)
    if comma_right != -1 and comma_right < sub_end:
        sub_end = comma_right

    return sub_start, sub_end


def _contains_any_marker(text: str, markers: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(marker)}\b", text) for marker in markers)


def is_cumulative_amount_context(normalized_text: str, start: int, end: int) -> bool:
    sent_start, sent_end = _sentence_bounds(normalized_text, start, end)
    return bool(RE_CUMULATIVE_AMOUNT.search(normalized_text[sent_start:sent_end]))


def is_already_applied_amount_context(normalized_text: str, start: int, end: int) -> bool:
    immediate_start = max(0, start - 36)
    immediate_end = min(len(normalized_text), end + 28)
    immediate_window = normalized_text[immediate_start:immediate_end]
    if _contains_any_marker(immediate_window, AMOUNT_RETROSPECTIVE_WINDOW_MARKERS):
        return True

    sub_start, sub_end = _subclause_bounds(normalized_text, start, end)
    subclause = normalized_text[sub_start:sub_end]
    sub_has_future = _contains_any_marker(subclause, AMOUNT_FUTURE_MARKERS)
    sub_has_applied = _contains_any_marker(subclause, AMOUNT_ALREADY_APPLIED_MARKERS)

    if sub_has_future:
        return False
    if sub_has_applied:
        return True

    sent_start, sent_end = _sentence_bounds(normalized_text, start, end)
    sentence = normalized_text[sent_start:sent_end]
    if _contains_any_marker(sentence, AMOUNT_FUTURE_MARKERS):
        return False
    return _contains_any_marker(sentence, AMOUNT_ALREADY_APPLIED_MARKERS)


def is_non_upcoming_amount_context(normalized_text: str, start: int, end: int) -> bool:
    return is_cumulative_amount_context(normalized_text, start, end) or is_already_applied_amount_context(
        normalized_text, start, end
    )


def extract_price_amounts(text: str, normalize_text_fn=None) -> list[dict[str, Any]]:
    """Extract fuel-linked TL/litre amounts from a single text block."""
    if not text or not str(text).strip():
        return []

    normalize_text_fn = normalize_text_fn or normalize_extraction_text
    normalized = normalize_text_fn(text)

    findings: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, float]] = set()
    lira_kurus_spans = [(match.start(), match.end()) for match in RE_LIRA_KURUS.finditer(normalized)]

    def register(amount: float, start: int, end: int) -> None:
        if not within_amount_limit(amount):
            return

        if is_non_upcoming_amount_context(normalized, start, end):
            return

        fuel, fuel_position = find_fuel_for_amount(normalized, start, end)

        if fuel is None:
            return

        direction = find_direction_near(normalized, start, end, fuel_position)

        if direction == "neutral":
            return

        amount_tl = round(abs(amount), 2)
        key = (fuel, direction, amount_tl)

        if key in seen_keys:
            return

        seen_keys.add(key)
        findings.append(
            {
                "fuel": fuel,
                "direction": direction,
                "amount_tl": amount_tl,
                "signed_amount_tl": signed_amount_tl(amount_tl, direction),
            }
        )

    def overlaps_lira_kurus_span(start: int, end: int) -> bool:
        return any(
            (start >= span_start and start < span_end) or (end > span_start and end <= span_end)
            for span_start, span_end in lira_kurus_spans
        )

    for match in RE_NUMERIC_TL.finditer(normalized):
        if overlaps_lira_kurus_span(match.start(), match.end()):
            continue

        amount = parse_numeric_token(match.group("num"))

        if amount is not None:
            register(amount, match.start(), match.end())

    for match in RE_LIRA_KURUS.finditer(normalized):
        lira = parse_numeric_token(match.group("lira"))
        kurus = parse_numeric_token(match.group("kurus"))

        if lira is not None and kurus is not None:
            register(lira + kurus / 100.0, match.start(), match.end())

    for match in RE_LIRA_KURUS_WRITTEN.finditer(normalized):
        lira_word = match.group("lira_word")
        lira = parse_numeric_token(lira_word) if lira_word.isdigit() else word_to_number(lira_word)
        kurus_value = kurus_word_to_int(match.group("kurus_word"))

        if lira is not None and kurus_value is not None:
            register(lira + kurus_value / 100.0, match.start(), match.end())

    for match in RE_KURUS_ONLY.finditer(normalized):
        if any(start <= match.start() and match.end() <= end for start, end in lira_kurus_spans):
            continue

        kurus = parse_numeric_token(match.group("kurus"))

        if kurus is not None:
            register(kurus / 100.0, match.start(), match.end())

    for match in RE_BIR_BUCUK_LIRA.finditer(normalized):
        register(1.5, match.start(), match.end())

    for match in RE_WRITTEN_LIRA_KURUS.finditer(normalized):
        lira_word = word_to_number(match.group("lira_word"))
        kurus_value = kurus_word_to_int(match.group("kurus_word"))

        if lira_word is not None and kurus_value is not None:
            register(lira_word + kurus_value / 100.0, match.start(), match.end())

    for match in RE_WRITTEN_LIRA.finditer(normalized):
        if RE_WRITTEN_LIRA_KURUS.search(normalized, match.start(), match.end()):
            continue

        if RE_BIR_BUCUK_LIRA.search(normalized, match.start(), match.end()):
            continue

        word = match.group("word")
        base = word_to_number(word)
        snippet = normalized[match.start() : match.end()]

        if base is None:
            continue

        amount = float(base)

        if "bucuk" in snippet and word == "bir":
            amount = 1.5
        elif "bucuk" in snippet:
            amount = base + 0.5

        register(amount, match.start(), match.end())

    return findings


def extract_price_amounts_from_fields(
    title: str | None,
    summary: str | None,
    description: str | None,
    normalize_text_fn,
    article_text: str | None = None,
) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[tuple[str, str, float]] = set()

    for field in (title, summary, description, article_text):
        if not field:
            continue

        for entry in extract_price_amounts(field, normalize_text_fn):
            key = (entry["fuel"], entry["direction"], entry["amount_tl"])

            if key in seen:
                continue

            seen.add(key)
            merged.append(entry)

    return merged


def explain_empty_extracted_amounts(
    title: str | None,
    summary: str | None,
    description: str | None,
    normalize_text_fn,
    article_text: str | None = None,
) -> list[str]:
    reasons: list[str] = []
    fields = {
        "title": title,
        "summary": summary,
        "description": description,
        "article_text": article_text,
    }

    for field_name, field_value in fields.items():
        if not field_value or not str(field_value).strip():
            reasons.append(f"{field_name}:bos")
            continue

        normalized = normalize_text_fn(str(field_value))
        findings = extract_price_amounts(field_value, normalize_text_fn)

        if findings:
            continue

        if not iter_fuel_mentions(normalized):
            reasons.append(f"{field_name}:yakit_eslesmesi_yok")
            continue

        if not (
            RE_NUMERIC_TL.search(normalized)
            or RE_LIRA_KURUS.search(normalized)
            or RE_LIRA_KURUS_WRITTEN.search(normalized)
            or RE_KURUS_ONLY.search(normalized)
            or RE_WRITTEN_LIRA.search(normalized)
            or RE_WRITTEN_LIRA_KURUS.search(normalized)
        ):
            reasons.append(f"{field_name}:tutar_kaliplari_yok")
            continue

        reasons.append(f"{field_name}:tutar_yon_eslesmedi")

    return reasons


def build_haberlerde_gecen_tutarlar(news_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sections = []

    for item in news_items:
        amounts = item.get("extracted_amounts") or []

        if not amounts:
            continue

        sections.append(
            {
                "headline": item.get("title") or "",
                "amounts": [
                    {
                        "fuel": amount["fuel"],
                        "direction": amount["direction"],
                        "amount_tl": amount["amount_tl"],
                    }
                    for amount in amounts
                ],
            }
        )

    return sections


def flatten_news_amount_extractions(news_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flattened = []

    for item in news_items:
        headline = item.get("title") or ""

        for amount in item.get("extracted_amounts") or []:
            flattened.append({**amount, "headline": headline})

    return flattened


def aggregate_news_amount_extractions(
    news_items: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], bool]:
    buckets: dict[tuple[str, str], list[float]] = {}

    for item in news_items:
        if item.get("bu_gece_already_applied"):
            continue
        for entry in item.get("extracted_amounts") or []:
            fuel = entry.get("fuel")
            direction = entry.get("direction")
            amount_tl = entry.get("amount_tl")

            if fuel is None or direction is None or amount_tl is None:
                continue

            key = (fuel, direction)
            buckets.setdefault(key, []).append(round(float(amount_tl), 2))

    aggregated: list[dict[str, Any]] = []
    any_disagreement = False

    for (fuel, direction), amounts in buckets.items():
        counter = Counter(amounts)
        majority_amount, _votes = counter.most_common(1)[0]
        source_disagreement = len(counter) > 1

        if source_disagreement:
            any_disagreement = True

        aggregated.append(
            {
                "fuel": fuel,
                "direction": direction,
                "amount_tl": majority_amount,
                "signed_amount_tl": signed_amount_tl(majority_amount, direction),
                "candidate_amounts_tl": sorted(counter.keys()),
                "source_disagreement": source_disagreement,
            }
        )

    return aggregated, any_disagreement


def reconcile_expected_amount(
    fuel: str,
    direction: str,
    groq_amount: Any,
    news_extractions: list[dict[str, Any]],
) -> float | None:
    if direction not in {"increase", "decrease"}:
        return None

    candidates = [
        entry
        for entry in news_extractions
        if entry.get("fuel") == fuel and entry.get("direction") == direction
    ]

    if not candidates:
        return None

    allowed_signed = {
        round(float(entry["signed_amount_tl"]), 2)
        for entry in candidates
        if entry.get("signed_amount_tl") is not None
    }
    candidate_magnitudes: set[float] = set()
    for entry in candidates:
        if entry.get("amount_tl") is not None:
            candidate_magnitudes.add(round(abs(float(entry["amount_tl"])), 2))
        elif entry.get("signed_amount_tl") is not None:
            candidate_magnitudes.add(round(abs(float(entry["signed_amount_tl"])), 2))
        for raw_candidate in entry.get("candidate_amounts_tl") or []:
            try:
                candidate_magnitudes.add(round(abs(float(raw_candidate)), 2))
            except (TypeError, ValueError):
                continue

    parsed_groq = parse_expected_amount_tl(groq_amount)

    if parsed_groq is not None:
        groq_signed = parsed_groq

        if direction == "increase" and groq_signed < 0:
            groq_signed = abs(groq_signed)
        elif direction == "decrease" and groq_signed > 0:
            groq_signed = -groq_signed

        groq_signed = round(groq_signed, 2)
        groq_mag = round(abs(groq_signed), 2)

        if groq_signed in allowed_signed:
            return groq_signed

        if groq_mag in candidate_magnitudes:
            return signed_amount_tl(groq_mag, direction)

        if any(abs(groq_mag - mag) <= 0.05 for mag in candidate_magnitudes):
            return signed_amount_tl(groq_mag, direction)

        return None

    if len(allowed_signed) == 1:
        return next(iter(allowed_signed))

    majority_candidates = [
        entry for entry in candidates if entry.get("amount_tl") is not None
    ]

    if majority_candidates:
        amounts = [round(float(entry["amount_tl"]), 2) for entry in majority_candidates]
        majority_amount = Counter(amounts).most_common(1)[0][0]

        for entry in majority_candidates:
            if round(float(entry["amount_tl"]), 2) == majority_amount:
                return round(float(entry["signed_amount_tl"]), 2)

    return None


def strip_news_title_source_suffix(title: str) -> str:
    if not title:
        return ""

    stripped = NEWS_TITLE_SOURCE_SUFFIX.sub("", title).strip()
    return stripped or title.strip()


def most_recent_istanbul_midnight(now: datetime) -> datetime:
    local = now.astimezone(now.tzinfo)
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if local > midnight:
        return midnight
    return midnight - timedelta(days=1)


def headline_age_hours(published_at: datetime | None, now: datetime) -> float | None:
    if published_at is None:
        return None

    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=now.tzinfo)

    delta = now - published_at.astimezone(now.tzinfo)
    return round(max(0.0, delta.total_seconds() / 3600), 2)


def title_implies_bu_gece(normalized_title: str) -> bool:
    return any(keyword in normalized_title for keyword in BU_GECE_KEYWORDS)


def is_bu_gece_already_applied(normalized_title: str, published_at: datetime | None, now: datetime) -> bool:
    if not title_implies_bu_gece(normalized_title) or published_at is None:
        return False

    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=now.tzinfo)

    return published_at.astimezone(now.tzinfo) < most_recent_istanbul_midnight(now)


def _to_istanbul_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=ISTANBUL_TZ)
    return value.astimezone(ISTANBUL_TZ)


def _parse_news_published_at(item: dict[str, Any]) -> datetime | None:
    parsed = item.get("published_at_parsed")
    if isinstance(parsed, datetime):
        return _to_istanbul_datetime(parsed)

    raw = item.get("published_at")
    if not raw:
        return None

    try:
        dt = datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
    except ValueError:
        return None

    return _to_istanbul_datetime(dt)


def resolve_bu_gece_reference_time(
    fuel: str,
    news_items: list[dict[str, Any]] | None,
    fallback: datetime,
) -> datetime:
    """Anchor 'bu gece' to the newest matching article time so next-day runs don't roll forward."""
    if not news_items:
        return fallback

    fuel_matches: list[datetime] = []
    all_dates: list[datetime] = []

    for item in news_items:
        if not isinstance(item, dict):
            continue
        published_at = _parse_news_published_at(item)
        if published_at is None:
            continue

        all_dates.append(published_at)
        text = normalize_extraction_text(
            f"{item.get('normalized_title') or item.get('title') or ''} {item.get('summary') or ''}"
        )
        mentioned_fuels = {mentioned for _, mentioned in iter_fuel_mentions(text)}
        if fuel in mentioned_fuels:
            fuel_matches.append(published_at)

    if fuel_matches:
        return max(fuel_matches)
    if all_dates:
        return max(all_dates)
    return fallback


def format_turkish_calendar_date(target_date: Any) -> str:
    """Format a date/datetime as exact Turkish calendar date with weekday (e.g. '15 Aralık Salı')."""
    if isinstance(target_date, datetime):
        target_date = _to_istanbul_datetime(target_date).date()
    month_name = TURKISH_MONTH_NAMES[target_date.month]
    weekday_name = TURKISH_WEEKDAY_NAMES[target_date.weekday()]
    return f"{target_date.day} {month_name} {weekday_name}"


def is_vague_timing(timing: str | None) -> bool:
    """True when timing is missing, neutral, or non-specific (like 'Yakında')."""
    normalized = normalize_extraction_text(timing or "")
    if not normalized:
        return True
    if normalized == normalize_extraction_text(DEFAULT_TIMING):
        return True
    return any(marker in normalized for marker in VAGUE_TIMING_MARKERS)


def resolve_timing_and_effective_at(
    reference: datetime,
    timing: str | None = None,
    normalized_title: str = "",
) -> tuple[str, datetime | None]:
    """Resolve full calendar display timing (never 'Yakında') and effective Istanbul midnight."""
    local = _to_istanbul_datetime(reference)
    raw_input = str(timing or "").strip()
    raw_timing = normalize_extraction_text(raw_input)
    has_bu_gece = title_implies_bu_gece(normalized_title) or "bu gece" in raw_timing

    if not has_bu_gece:
        if "gundemde degisim yok" in raw_timing:
            return DEFAULT_TIMING, None
        if not raw_timing or any(marker in raw_timing for marker in VAGUE_TIMING_MARKERS):
            return PENDING_TIMING, None

    if has_bu_gece:
        target_date = local.date()
        # Daytime & evening news (>= 06:00 TR) mean tonight's upcoming midnight; only 00:00-05:59 targets today's midnight.
        if local.hour >= BU_GECE_MORNING_CUTOFF_HOUR:
            target_date = local.date() + timedelta(days=1)
        effective_dt = datetime(target_date.year, target_date.month, target_date.day, tzinfo=ISTANBUL_TZ)
        return f"{format_turkish_calendar_date(target_date)} {TIMING_MIDNIGHT_DISPLAY}", effective_dt

    is_night = "gece" in raw_timing
    has_explicit_midnight = "00:01" in raw_timing or "00.00" in raw_timing or "00:00" in raw_timing

    month_match = RE_TURKISH_MONTH_DATE.search(raw_timing)
    if month_match:
        day = int(month_match.group("day"))
        month = TURKISH_MONTHS[month_match.group("month")]
        year = local.year + (1 if month == 1 and local.month == 12 else 0)
        try:
            event_date = datetime(year, month, day, tzinfo=ISTANBUL_TZ).date()
        except ValueError:
            event_date = None
        if event_date is not None:
            effective_date = event_date + timedelta(days=1) if is_night else event_date
            effective_dt = datetime(effective_date.year, effective_date.month, effective_date.day, tzinfo=ISTANBUL_TZ)
            label = format_turkish_calendar_date(event_date)
            if is_night:
                label = f"{label} gecesi"
            elif has_explicit_midnight:
                label = f"{label} {TIMING_MIDNIGHT_DISPLAY}"
            return label, effective_dt

    weekday_match = RE_TURKISH_WEEKDAY.search(raw_timing)
    if weekday_match:
        target_wd = TURKISH_WEEKDAYS[weekday_match.group("weekday")]
        days_ahead = (target_wd - local.weekday()) % 7
        event_date = local.date() + timedelta(days=days_ahead)
        effective_date = event_date + timedelta(days=1) if is_night else event_date
        effective_dt = datetime(effective_date.year, effective_date.month, effective_date.day, tzinfo=ISTANBUL_TZ)
        label = format_turkish_calendar_date(event_date)
        if is_night:
            label = f"{label} gecesi"
        return label, effective_dt

    if "yarin" in raw_timing:
        offset = 2 if (is_night and local.hour >= BU_GECE_MORNING_CUTOFF_HOUR) else 1
        effective_date = local.date() + timedelta(days=offset)
        effective_dt = datetime(effective_date.year, effective_date.month, effective_date.day, tzinfo=ISTANBUL_TZ)
        event_date = effective_date - timedelta(days=1) if is_night else effective_date
        label = format_turkish_calendar_date(event_date)
        if is_night:
            label = f"{label} gecesi"
        return label, effective_dt

    return raw_input, None


def format_timing_with_calendar_date(
    reference: datetime,
    timing: str | None = None,
    normalized_title: str = "",
) -> str:
    """Format expected-change timing with exact calendar date (e.g. '15 Aralık Salı gecesi')."""
    label, _ = resolve_timing_and_effective_at(reference, timing=timing, normalized_title=normalized_title)
    return label


def compute_timing_effective_at(
    reference: datetime,
    timing: str | None = None,
    normalized_title: str = "",
) -> datetime | None:
    """Istanbul midnight when an expected pump change ('bu gece', weekday, or date) applies."""
    _, effective_dt = resolve_timing_and_effective_at(
        reference,
        timing=timing,
        normalized_title=normalized_title,
    )
    return effective_dt


def compute_bu_gece_effective_at(
    reference: datetime,
    timing: str | None = None,
    normalized_title: str = "",
) -> datetime | None:
    """Backward-compatible wrapper resolving 'bu gece' and explicit day/date midnights."""
    return compute_timing_effective_at(reference, timing=timing, normalized_title=normalized_title)


def _extract_candidate_timing_from_text(
    text: str,
    item_ref: datetime,
    now_local: datetime,
    published_at: datetime | None,
) -> tuple[str, datetime] | None:
    normalized = normalize_extraction_text(text)
    if not normalized:
        return None

    item_local = _to_istanbul_datetime(item_ref)

    if title_implies_bu_gece(normalized) and not is_bu_gece_already_applied(normalized, published_at, now_local):
        label, effective_dt = resolve_timing_and_effective_at(item_local, timing="Bu gece yarısı")
        if effective_dt is not None and effective_dt.date() >= now_local.date():
            return label, effective_dt

    connecting = RE_CONNECTING_NIGHT.search(normalized)
    if connecting:
        phrase = f"{connecting.group('weekday')} gecesi"
        label, effective_dt = resolve_timing_and_effective_at(item_local, timing=phrase)
        if effective_dt is not None and effective_dt.date() >= now_local.date():
            return label, effective_dt

    explicit_date = RE_EXPLICIT_CHANGE_DATE.search(normalized)
    if explicit_date:
        day = int(explicit_date.group("day"))
        month_name = explicit_date.group("month")
        is_night = "gece" in explicit_date.group("modifier")
        phrase = f"{day} {month_name} gecesi" if is_night else f"{day} {month_name}"
        label, effective_dt = resolve_timing_and_effective_at(item_local, timing=phrase)
        if effective_dt is not None:
            event_date = effective_dt.date() - timedelta(days=1) if is_night else effective_dt.date()
            if event_date >= now_local.date() and effective_dt.date() >= now_local.date():
                return label, effective_dt

    explicit_weekday = RE_EXPLICIT_WEEKDAY_CHANGE.search(normalized)
    if explicit_weekday:
        is_night = "gece" in explicit_weekday.group("modifier")
        phrase = f"{explicit_weekday.group('weekday')} gecesi" if is_night else explicit_weekday.group("weekday")
        label, effective_dt = resolve_timing_and_effective_at(item_local, timing=phrase)
        if effective_dt is not None:
            event_date = effective_dt.date() - timedelta(days=1) if is_night else effective_dt.date()
            if event_date > item_local.date() or is_night or "itibaren" in normalized or "gecerli" in normalized:
                if effective_dt.date() >= now_local.date():
                    return label, effective_dt

    explicit_yarin = RE_EXPLICIT_YARIN_CHANGE.search(normalized)
    if explicit_yarin:
        is_night = "gece" in explicit_yarin.group("modifier")
        phrase = "yarın gece" if is_night else "yarından itibaren"
        label, effective_dt = resolve_timing_and_effective_at(item_local, timing=phrase)
        if effective_dt is not None and effective_dt.date() >= now_local.date():
            return label, effective_dt

    return None


def infer_timing_from_news_items(
    fuel: str,
    news_items: list[dict[str, Any]] | None,
    reference_time: datetime,
    *,
    allow_general_fallback: bool = True,
) -> tuple[str, datetime] | None:
    """Infer an unambiguous future calendar timing from relevant news items when Groq omitted one."""
    if not news_items:
        return None

    now_local = _to_istanbul_datetime(reference_time)
    fuel_specific: list[tuple[str, datetime]] = []
    general_akaryakit: list[tuple[str, datetime]] = []

    for item in news_items:
        if not isinstance(item, dict) or item.get("bu_gece_already_applied"):
            continue
        raw_title = str(item.get("title") or "").strip()
        if raw_title.endswith("?"):
            continue
        age_hours = item.get("age_hours")
        if age_hours is not None and age_hours > TIMING_NEWS_MAX_AGE_HOURS:
            continue

        norm_title = normalize_extraction_text(item.get("normalized_title") or raw_title)
        title_fuels = {mentioned for _, mentioned in iter_fuel_mentions(norm_title)}
        is_fuel_match = bool(fuel) and fuel in title_fuels
        is_general_fuel = allow_general_fallback and (not title_fuels or not fuel) and any(
            keyword in norm_title for keyword in ("akaryakit", "tabela", "pompa", "benzin", "motorin", "mazot", "lpg", "otogaz")
        )
        if not is_fuel_match and not is_general_fuel:
            continue

        published_at = _parse_news_published_at(item)
        item_ref = published_at or now_local
        combined = " ".join(
            str(part)
            for part in (raw_title, item.get("summary"), item.get("description"), item.get("article_text"))
            if part
        )
        candidate = _extract_candidate_timing_from_text(combined, item_ref, now_local, published_at)
        if candidate is None:
            continue

        if is_fuel_match:
            fuel_specific.append(candidate)
        else:
            general_akaryakit.append(candidate)

    chosen_pool = fuel_specific or (general_akaryakit if allow_general_fallback else [])
    unique = list(dict.fromkeys(chosen_pool))
    if len(unique) == 1:
        return unique[0]
    return None


def enrich_news_item(item: dict[str, Any], now: datetime, normalize_text_fn) -> dict[str, Any]:
    title = strip_news_title_source_suffix(item.get("title") or "")
    normalized_title = normalize_text_fn(title)
    published_at = item.get("published_at_parsed")

    enriched = dict(item)
    enriched["title"] = title
    enriched["normalized_title"] = normalized_title
    enriched["age_hours"] = headline_age_hours(published_at, now)
    enriched["bu_gece_already_applied"] = is_bu_gece_already_applied(
        normalized_title,
        published_at,
        now,
    )
    if enriched["bu_gece_already_applied"]:
        enriched["extracted_amounts"] = []
        enriched["amount_extraction_notes"] = ["bu_gece_zaten_uygulandi"]
    else:
        enriched["extracted_amounts"] = extract_price_amounts_from_fields(
            title,
            item.get("summary"),
            item.get("description"),
            normalize_text_fn,
            item.get("article_text"),
        )

    if not enriched["extracted_amounts"] and not enriched["bu_gece_already_applied"]:
        reasons = explain_empty_extracted_amounts(
            title,
            item.get("summary"),
            item.get("description"),
            normalize_text_fn,
            item.get("article_text"),
        )
        enriched["amount_extraction_notes"] = reasons
        print(
            "Haber tutar cikarimi bos: "
            f"kaynak={item.get('source')!r} baslik={title[:80]!r} nedenler={','.join(reasons)}"
        )

    return enriched


def compute_pump_averages(price_rows: list[dict[str, Any]], parse_float_fn) -> dict[str, float | None]:
    benzin_vals = []
    motorin_vals = []
    lpg_vals = []

    for row in price_rows:
        benzin = parse_float_fn(row.get("benzin_95"))
        motorin = parse_float_fn(row.get("motorin"))
        lpg = parse_float_fn(row.get("lpg"))

        if benzin is not None:
            benzin_vals.append(benzin)
        if motorin is not None:
            motorin_vals.append(motorin)
        if lpg is not None:
            lpg_vals.append(lpg)

    def average(values: list[float]) -> float | None:
        if not values:
            return None
        return round(sum(values) / len(values), 2)

    return {
        "Benzin": average(benzin_vals),
        "Motorin": average(motorin_vals),
        "LPG": average(lpg_vals),
        "city_count": len(price_rows),
    }


def format_gecmis_trend(gecmis_rows: list[dict[str, Any]], parse_float_fn) -> list[dict[str, Any]]:
    trend = []

    for row in gecmis_rows:
        trend.append(
            {
                "date": row.get("tarih"),
                "benzin_tl": parse_float_fn(row.get("benzin_95")),
                "motorin_tl": parse_float_fn(row.get("motorin")),
                "lpg_tl": parse_float_fn(row.get("lpg")),
                "benzin_change_tl": parse_float_fn(row.get("benzin_degisim")),
                "motorin_change_tl": parse_float_fn(row.get("motorin_degisim")),
                "lpg_change_tl": parse_float_fn(row.get("lpg_degisim")),
            }
        )

    return trend


def macro_change_percent(history: list[dict[str, Any]], value_field: str) -> float | None:
    if len(history) < 2:
        return None

    current = history[-1].get(value_field)
    previous = history[-2].get(value_field)

    if current is None or previous in (None, 0):
        return None

    return round(((float(current) - float(previous)) / float(previous)) * 100, 2)


def build_macro_snapshot(brent_history: list[dict[str, Any]], usd_history: list[dict[str, Any]]) -> dict[str, Any]:
    brent_latest = brent_history[-1] if brent_history else None
    usd_latest = usd_history[-1] if usd_history else None

    return {
        "brent_usd": brent_latest.get("price") if brent_latest else None,
        "brent_change_pct": macro_change_percent(
            [{"price": item.get("price")} for item in brent_history],
            "price",
        ),
        "usd_try": usd_latest.get("rate") if usd_latest else None,
        "usd_try_change_pct": macro_change_percent(
            [{"price": item.get("rate")} for item in usd_history],
            "price",
        ),
    }


def parse_expected_amount_tl(value: Any) -> float | None:
    if value is None:
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        number = float(value)
    else:
        normalized = str(value).strip().replace(",", ".")
        if not normalized:
            return None
        try:
            number = float(normalized)
        except ValueError:
            return None

    if not (number == number and abs(number) != float("inf")):
        return None

    return round(number, 2)


def normalize_signal_fuel(fuel: Any) -> str | None:
    if fuel is None:
        return None

    name = str(fuel).strip()

    if name in ALLOWED_SIGNAL_FUELS:
        return name

    aliases = {
        "LPG (Otogaz)": "LPG",
        "Otogaz": "LPG",
    }

    return aliases.get(name)


def normalize_signal_direction(direction: Any) -> str:
    value = str(direction or "neutral").strip().lower()

    if value in {"increase", "artis", "artış", "up", "zam"}:
        return "increase"

    if value in {"decrease", "indirim", "down", "dusus", "düşüş"}:
        return "decrease"

    return "neutral"


def parse_groq_fuel_signals(
    parsed: dict[str, Any],
    current_prices: dict[str, float | None],
    news_extractions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    news_extractions = news_extractions or []
    raw_signals = parsed.get("signals")

    if not isinstance(raw_signals, list):
        return build_neutral_fuel_signals(current_prices)

    by_fuel: dict[str, dict[str, Any]] = {}

    for entry in raw_signals:
        if not isinstance(entry, dict):
            continue

        fuel = normalize_signal_fuel(entry.get("fuel"))

        if fuel is None:
            continue

        direction = normalize_signal_direction(entry.get("direction"))
        current_price = current_prices.get(fuel)

        if direction not in {"increase", "decrease"}:
            direction = "neutral"

        amount = None

        if direction != "neutral":
            amount = reconcile_expected_amount(
                fuel,
                direction,
                entry.get("expected_amount_tl"),
                news_extractions,
            )

        if direction == "neutral":
            amount = None

        expected_price = None
        if current_price is not None and amount is not None:
            expected_price = round(current_price + amount, 2)

        entry_timing = str(entry.get("timing") or "").strip() or None
        by_fuel[fuel] = {
            "fuel": fuel,
            "direction": direction,
            "expected_amount_tl": amount,
            "expected_amount": amount,
            "current_price": current_price,
            "expected_price": expected_price,
            "timing": entry_timing,
            "reason": str(entry.get("reason") or "").strip(),
        }

    return [
        by_fuel.get(
            fuel,
            {
                "fuel": fuel,
                "direction": "neutral",
                "expected_amount_tl": None,
                "expected_amount": None,
                "current_price": current_prices.get(fuel),
                "expected_price": None,
                "reason": "",
            },
        )
        for fuel in ("Benzin", "Motorin", "LPG")
    ]


def build_neutral_fuel_signals(current_prices: dict[str, float | None]) -> list[dict[str, Any]]:
    return [
        {
            "fuel": fuel,
            "direction": "neutral",
            "expected_amount_tl": None,
            "expected_amount": None,
            "current_price": current_prices.get(fuel),
            "expected_price": None,
            "reason": "",
        }
        for fuel in ("Benzin", "Motorin", "LPG")
    ]


def format_tl_amount(value: float | None) -> str:
    if value is None:
        return "--"

    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_signed_tl_amount(value: float | None) -> str:
    if value is None:
        return ""

    prefix = "+" if value > 0 else ""
    return f"{prefix}{format_tl_amount(value)}"


def active_directional_signals(signals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        signal
        for signal in signals
        if signal.get("fuel") in ALLOWED_SIGNAL_FUELS
        and signal.get("direction") in {"increase", "decrease"}
    ]


def build_fallback_signal_summary(signals: list[dict[str, Any]]) -> str:
    active = active_directional_signals(signals)

    if not active:
        return NO_CHANGE_SUMMARY

    parts = []

    for fuel in ("Motorin", "Benzin", "LPG"):
        signal = next((entry for entry in signals if entry.get("fuel") == fuel), None)

        if not signal or signal.get("direction") not in {"increase", "decrease"}:
            continue

        arrow = SUMMARY_ARROW_UP if signal["direction"] == "increase" else SUMMARY_ARROW_DOWN
        amount = signal.get("expected_amount_tl")

        if amount is None:
            parts.append(f"{fuel} {arrow} (tutar belirsiz)")
        else:
            parts.append(f"{fuel} {arrow} {format_tl_amount(abs(float(amount)))} TL")

    return "; ".join(parts) if parts else NO_CHANGE_SUMMARY


def _summary_part_for_fuel(summary: str, fuel: str) -> str | None:
    for part in summary.split(";"):
        cleaned = part.strip()

        if fuel.lower() in cleaned.lower():
            return cleaned

    return None


def _parse_amount_from_summary_part(part: str) -> float | None:
    match = re.search(r"(\d{1,2}(?:[.,]\d{1,2})?)\s*tl", part.lower())

    if not match:
        return None

    return parse_numeric_token(match.group(1))


def validate_groq_summary(summary: str, signals: list[dict[str, Any]]) -> bool:
    if not summary or len(summary.strip()) > MAX_GROQ_SUMMARY_CHARS:
        return False

    text = summary.strip()
    active = active_directional_signals(signals)

    if not active:
        return text == NO_CHANGE_SUMMARY

    if text == NO_CHANGE_SUMMARY:
        return False

    for signal in active:
        fuel = signal["fuel"]
        part = _summary_part_for_fuel(text, fuel)

        if not part:
            return False

        expected_arrow = SUMMARY_ARROW_UP if signal["direction"] == "increase" else SUMMARY_ARROW_DOWN

        if expected_arrow not in part:
            return False

        amount = signal.get("expected_amount_tl")

        if amount is None:
            if "(tutar belirsiz)" not in part.lower():
                return False
            continue

        parsed_amount = _parse_amount_from_summary_part(part)

        if parsed_amount is None:
            return False

        if round(parsed_amount, 2) != round(abs(float(amount)), 2):
            return False

    return True


def resolve_market_summary(groq_summary: str | None, signals: list[dict[str, Any]]) -> str:
    if groq_summary and validate_groq_summary(groq_summary, signals):
        return groq_summary.strip()

    return build_fallback_signal_summary(signals)


def fuel_name_for_summary(fuel: str, capitalize: bool) -> str:
    if fuel == "LPG":
        return "LPG"

    label = fuel.lower()

    if capitalize:
        return label[0].upper() + label[1:]

    return label


def fuel_dative_label(fuel: str) -> str:
    if fuel == "Motorin":
        return "Motorine"

    if fuel == "Benzin":
        return "Benzine"

    return "LPG'ye"


def build_summary_clause(signal: dict[str, Any], capitalize_fuel: bool) -> str | None:
    fuel = signal.get("fuel")
    direction = signal.get("direction")

    if fuel not in ALLOWED_SIGNAL_FUELS or direction not in {"increase", "decrease"}:
        return None

    verb = "artacak" if direction == "increase" else "düşecek"
    amount = signal.get("expected_amount_tl")

    if amount is not None:
        magnitude = abs(float(amount))
        fuel_label = fuel_name_for_summary(fuel, capitalize_fuel)

        if magnitude >= 1:
            return f"{fuel_label} {format_tl_amount(magnitude)} lira {verb}"

        kurus = int(round(magnitude * 100))
        return f"{fuel_label} {kurus} kuruş {verb}"

    dative = fuel_dative_label(fuel)

    if direction == "increase":
        return f"{dative} zam bekleniyor"

    return f"{dative} indirim bekleniyor"


def build_deterministic_market_summary(signals: list[dict[str, Any]]) -> str:
    clauses = []

    for fuel in ("Motorin", "Benzin", "LPG"):
        signal = next((entry for entry in signals if entry.get("fuel") == fuel), None)

        if not signal:
            continue

        clause = build_summary_clause(signal, capitalize_fuel=not clauses)

        if clause:
            clauses.append(clause)

    if not clauses:
        return "Fiyat değişikliği beklenmiyor."

    summary = ", ".join(clauses)
    return f"{summary[0].upper()}{summary[1:]}."


def derive_overall_direction(signals: list[dict[str, Any]]) -> str:
    active_directions = {
        signal.get("direction")
        for signal in signals
        if signal.get("direction") in {"increase", "decrease"}
        and signal.get("expected_amount_tl") is not None
    }

    if not active_directions:
        return "neutral"

    scored = [
        signal
        for signal in signals
        if signal.get("direction") in active_directions
        and signal.get("expected_amount_tl") is not None
    ]
    scored.sort(key=lambda item: abs(float(item.get("expected_amount_tl") or 0)), reverse=True)
    return scored[0]["direction"]


def _is_acceptable_resolved_timing(
    candidate: str,
    resolved_timing: str,
    resolved_effective_dt: datetime | None,
    reference_time: datetime,
) -> bool:
    if is_vague_timing(resolved_timing) or resolved_effective_dt is None:
        return False

    now_local = _to_istanbul_datetime(reference_time)
    if resolved_effective_dt > now_local:
        return True

    # Overnight 'bu gece' expectations published yesterday stay valid on that morning's summary.
    normalized_candidate = normalize_extraction_text(candidate)
    return "bu gece" in normalized_candidate and resolved_effective_dt.date() == now_local.date()


def resolve_candidate_timing(
    candidates: tuple[Any, ...],
    signal_ref: datetime,
    reference_time: datetime,
    fuel: str = "",
    news_items: list[dict[str, Any]] | None = None,
    *,
    allow_general_fallback: bool = True,
) -> tuple[str, datetime | None]:
    """Pick first non-stale future timing candidate, else infer from news items or return pending."""
    for raw_candidate in candidates:
        candidate = str(raw_candidate or "").strip()
        if not candidate or is_vague_timing(candidate):
            continue
        resolved_timing, resolved_effective_dt = resolve_timing_and_effective_at(
            signal_ref,
            timing=candidate,
            normalized_title="",
        )
        if _is_acceptable_resolved_timing(candidate, resolved_timing, resolved_effective_dt, reference_time):
            return resolved_timing, resolved_effective_dt

    if news_items is not None:
        inferred = infer_timing_from_news_items(
            fuel,
            news_items,
            reference_time,
            allow_general_fallback=allow_general_fallback,
        )
        if inferred is not None:
            return inferred

    return PENDING_TIMING, None


def build_mobile_fuel_signals(
    parsed_signals: list[dict[str, Any]],
    confidence: str,
    score: int,
    timing: str | None = None,
    reference_time: datetime | None = None,
    news_items: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    timing_value = str(timing or "").strip() or PENDING_TIMING
    mobile_signals = []
    reference_time = reference_time or datetime.now(ISTANBUL_TZ)

    directional_entries = [
        entry for entry in parsed_signals if entry.get("direction") in {"increase", "decrease"}
    ]
    has_mixed_per_fuel_timing = len(directional_entries) > 1 and any(
        entry.get("timing") and not is_vague_timing(entry.get("timing")) for entry in directional_entries
    )

    for signal in parsed_signals:
        direction = signal.get("direction", "neutral")
        fuel = signal.get("fuel", "Yakıt")
        amount = signal.get("expected_amount")
        signal_ref = resolve_bu_gece_reference_time(fuel, news_items, reference_time)

        effective_at = None
        if direction == "neutral":
            fuel_score = 0
            fuel_confidence = DEFAULT_CONFIDENCE
            fuel_timing = DEFAULT_TIMING
            fuel_amount = 0.0
            effective_dt = None
        else:
            fuel_score = max(score, 85)
            fuel_confidence = confidence or DEFAULT_CONFIDENCE
            fuel_amount = amount if amount is not None else 0.0
            own_timing = signal.get("timing")
            use_shared_fallback = not (
                has_mixed_per_fuel_timing and (not own_timing or is_vague_timing(own_timing))
            )
            candidates = (own_timing, timing_value) if use_shared_fallback else (own_timing,)
            fuel_timing, effective_dt = resolve_candidate_timing(
                candidates,
                signal_ref=signal_ref,
                reference_time=reference_time,
                fuel=fuel,
                news_items=news_items,
                allow_general_fallback=use_shared_fallback,
            )

        if effective_dt is not None:
            effective_at = effective_dt.isoformat()

        mobile_signals.append(
            {
                "fuel": fuel,
                "direction": direction,
                "confidence": fuel_confidence,
                "score": fuel_score,
                "label": "artis baskisi" if direction == "increase" else "indirim baskisi" if direction == "decrease" else "notr",
                "expected_amount": fuel_amount,
                "expected_amount_tl": signal.get("expected_amount_tl"),
                "current_price": signal.get("current_price"),
                "expected_price": signal.get("expected_price"),
                "reason": signal.get("reason", ""),
                "timing": fuel_timing,
                "effective_at": effective_at,
            }
        )

    return mobile_signals


def _parse_iso_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return _to_istanbul_datetime(value)
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=ISTANBUL_TZ)
    return _to_istanbul_datetime(parsed)


def _signal_amount_abs(signal: dict[str, Any]) -> float | None:
    raw = signal.get("expected_amount_tl")
    if raw is None:
        raw = signal.get("expected_amount")
    if raw is None:
        return None
    try:
        parsed = abs(float(raw))
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _signals_match_for_timing_retention(
    current: dict[str, Any],
    previous: dict[str, Any],
) -> bool:
    if not isinstance(current, dict) or not isinstance(previous, dict):
        return False
    if current.get("fuel") != previous.get("fuel"):
        return False

    direction = current.get("direction")
    if direction not in {"increase", "decrease"} or direction != previous.get("direction"):
        return False

    cur_amt = _signal_amount_abs(current)
    prev_amt = _signal_amount_abs(previous)
    if cur_amt is not None and prev_amt is not None:
        tolerance = max(0.5, 0.35 * max(cur_amt, prev_amt))
        return abs(cur_amt - prev_amt) <= tolerance
    return True


def carry_forward_unresolved_timing(
    fuel_signals: list[dict[str, Any]],
    previous_signals: list[dict[str, Any]] | None,
    reference_time: datetime,
) -> list[dict[str, Any]]:
    """Retain an unexpired prior explicit timing when a repeat run only got vague/pending timing."""
    if not fuel_signals or not previous_signals:
        return fuel_signals

    now_local = _to_istanbul_datetime(reference_time)
    prev_by_fuel = {
        entry.get("fuel"): entry
        for entry in previous_signals
        if isinstance(entry, dict) and entry.get("fuel")
    }

    updated: list[dict[str, Any]] = []
    for signal in fuel_signals:
        copy = dict(signal)
        current_timing = copy.get("timing")
        current_effective_at = copy.get("effective_at")

        if copy.get("direction") in {"increase", "decrease"}:
            previous = prev_by_fuel.get(copy.get("fuel"))
            if previous and _signals_match_for_timing_retention(copy, previous):
                prev_timing = str(previous.get("timing") or "").strip()
                prev_effective_dt = _parse_iso_datetime(previous.get("effective_at"))
                if prev_effective_dt is not None and prev_effective_dt > now_local:
                    if is_vague_timing(current_timing) and current_effective_at is None:
                        if prev_timing and not is_vague_timing(prev_timing):
                            copy["timing"] = prev_timing
                            copy["effective_at"] = prev_effective_dt.isoformat()
                    if copy.get("expected_amount_tl") is None and previous.get("expected_amount_tl") is not None:
                        copy["expected_amount_tl"] = previous.get("expected_amount_tl")
                        if previous.get("expected_amount") is not None:
                            copy["expected_amount"] = previous.get("expected_amount")
                        if copy.get("expected_price") is None and previous.get("expected_price") is not None:
                            copy["expected_price"] = previous.get("expected_price")

        updated.append(copy)

    return updated


def _has_fresh_future_news_for_fuel(
    fuel: str,
    direction: str,
    news_items: list[dict[str, Any]] | None,
    reference_time: datetime,
) -> bool:
    """True if a non-question article published today explicitly targets a future date > today."""
    if not news_items:
        return False

    now_local = _to_istanbul_datetime(reference_time)
    today = now_local.date()
    dir_hints = INCREASE_HINTS if direction == "increase" else DECREASE_HINTS

    for item in news_items:
        if not isinstance(item, dict) or item.get("bu_gece_already_applied"):
            continue
        published_at = _parse_news_published_at(item)
        if published_at is None or published_at.date() != today:
            continue

        raw_title = str(item.get("title") or "").strip()
        if not raw_title or "?" in raw_title:
            continue

        norm_title = normalize_extraction_text(item.get("normalized_title") or raw_title)
        title_fuels = {mentioned for _, mentioned in iter_fuel_mentions(norm_title)}
        if fuel not in title_fuels:
            continue

        combined = " ".join(
            str(part)
            for part in (raw_title, item.get("summary"), item.get("description"), item.get("article_text"))
            if part
        )
        norm_combined = normalize_extraction_text(combined)
        if not any(hint in norm_combined for hint in dir_hints):
            continue

        candidate = _extract_candidate_timing_from_text(combined, published_at, now_local, published_at)
        if candidate is not None:
            _label, effective_dt = candidate
            if effective_dt.date() > today:
                return True

    return False


def suppress_already_realized_fuel_signals(
    fuel_signals: list[dict[str, Any]],
    price_items: list[dict[str, Any]] | None,
    gecmis_trend: list[dict[str, Any]] | None,
    news_items: list[dict[str, Any]] | None,
    reference_time: datetime,
    *,
    min_actual_change_tl: float = 0.50,
    min_city_count: int = 5,
    tolerance_tl: float = 0.75,
    tolerance_ratio: float = 0.35,
) -> list[dict[str, Any]]:
    """Suppress directional fuel signals whose matching pump change already landed today."""
    if not fuel_signals:
        return fuel_signals

    now_local = _to_istanbul_datetime(reference_time)
    today_str = now_local.strftime("%Y-%m-%d")

    realized_today: dict[str, tuple[str, float]] = {}

    for item in price_items or []:
        if not isinstance(item, dict):
            continue
        fuel = normalize_signal_fuel(item.get("fuel"))
        direction = normalize_signal_direction(item.get("direction"))
        city_count = int(item.get("city_count") or 0)
        try:
            avg_diff = abs(float(item.get("average_diff") or 0.0))
        except (TypeError, ValueError):
            avg_diff = 0.0

        if fuel and direction in {"increase", "decrease"} and city_count >= min_city_count and avg_diff >= min_actual_change_tl:
            realized_today[fuel] = (direction, round(avg_diff, 2))

    gecmis_field_to_fuel = (
        ("benzin_change_tl", "Benzin"),
        ("motorin_change_tl", "Motorin"),
        ("lpg_change_tl", "LPG"),
    )
    for row in gecmis_trend or []:
        if not isinstance(row, dict) or str(row.get("date") or "") != today_str:
            continue
        for field, fuel in gecmis_field_to_fuel:
            if fuel in realized_today:
                continue
            raw_val = row.get(field)
            if raw_val is None:
                continue
            try:
                change = float(raw_val)
            except (TypeError, ValueError):
                continue
            if abs(change) >= min_actual_change_tl:
                realized_today[fuel] = ("increase" if change > 0 else "decrease", round(abs(change), 2))

    if not realized_today:
        return fuel_signals

    updated: list[dict[str, Any]] = []
    for signal in fuel_signals:
        copy = dict(signal)
        fuel = copy.get("fuel")
        direction = copy.get("direction")

        if fuel in realized_today and direction in {"increase", "decrease"}:
            realized_dir, actual_abs = realized_today[fuel]
            if realized_dir == direction:
                expected_abs = _signal_amount_abs(copy)
                within_tol = (
                    expected_abs is None
                    or abs(actual_abs - expected_abs) <= max(tolerance_tl, expected_abs * tolerance_ratio)
                )
                if within_tol and not _has_fresh_future_news_for_fuel(fuel, direction, news_items, now_local):
                    copy["direction"] = "neutral"
                    copy["confidence"] = DEFAULT_CONFIDENCE
                    copy["score"] = 0
                    copy["label"] = "notr"
                    copy["expected_amount"] = 0.0
                    copy["expected_amount_tl"] = None
                    copy["expected_price"] = None
                    copy["timing"] = DEFAULT_TIMING
                    copy["effective_at"] = None

        updated.append(copy)

    return updated
