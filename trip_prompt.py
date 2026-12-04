"""Extract supported trip details from a short, local text brief."""

import re
from datetime import date, timedelta

from catalog import CITIES, INTERESTS, ORIGINS

CITY_PATTERN = "|".join(map(re.escape, CITIES))
ORIGIN_PATTERN = "|".join(map(re.escape, ORIGINS))
INTEREST_TERMS = {
    "Culture": r"culture|cultural|museums?|heritage",
    "Food": r"food|dining|restaurants?",
    "Nature": r"nature|outdoors?|waterfront|parks?",
    "Family": r"family|kids|children|child-friendly",
}


def parse_brief(text: str, current: dict, today: date) -> dict:
    """Return only requested edits. Keep unstated settings as they are."""
    edits = {}
    origin = re.search(rf"\bfrom\s+({ORIGIN_PATTERN})\b", text, re.IGNORECASE)
    if origin:
        edits["origin"] = next(city for city in ORIGINS if city.casefold() == origin[1].casefold())

    base = re.search(
        rf"\b(?<!day trip )(?<!day trips )(?:in|base (?:is|to))\s+({CITY_PATTERN})\b",
        text,
        re.IGNORECASE,
    )
    if base:
        edits["base"] = next(city for city in CITIES if city.casefold() == base[1].casefold())
    base_city = edits.get("base", current["base"])
    excursions = re.search(r"\b(?:day trips? (?:to|in)|visit)\s+([^.;\n]+)", text, re.IGNORECASE)
    if not excursions:
        excursions = re.search(
            rf"\b((?:{CITY_PATTERN})(?:\s*(?:,|and|&)\s*(?:{CITY_PATTERN}))*)\s+day trips?\b",
            text,
            re.IGNORECASE,
        )
    if re.search(r"\b(?:no|remove all|skip all) day trips?\b", text, re.IGNORECASE):
        edits["day_trips"] = []
    elif excursions:
        matches = re.findall(rf"\b({CITY_PATTERN})\b", excursions[1], re.IGNORECASE)
        stops = [next(city for city in CITIES if city.casefold() == match.casefold()) for match in matches]
        edits["day_trips"] = list(dict.fromkeys(city for city in stops if city != base_city))

    budget = re.search(r"\bAED\s*([\d,]+)(?![\d,]|\.\d)|\b([\d,]+)\s*AED\b", text, re.IGNORECASE)
    if budget:
        value = int((budget[1] or budget[2]).replace(",", ""))
        if value < 1:
            raise ValueError("Enter a positive whole-AED budget.")
        edits["budget"] = value

    travelers = re.search(r"\b(\d+)\s+(?:travelers?|travellers?|people|persons?|adults?)\b", text, re.IGNORECASE)
    if travelers:
        count = int(travelers[1])
        if not 1 <= count <= 8:
            raise ValueError("Choose between one and eight travelers.")
        edits["travelers"] = count

    styles = [name for name in INTERESTS if re.search(rf"\b(?:{INTEREST_TERMS[name]})\b", text, re.IGNORECASE)]
    if styles:
        edits["interests"] = styles

    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)
    duration = re.search(r"\b(\d+)\s+(nights?|days?)\b", text, re.IGNORECASE)
    if dates or duration:
        try:
            if len(dates) > 2:
                raise ValueError("Enter one arrival date or an arrival and departure date.")
            arrival = date.fromisoformat(dates[0]) if dates else current["arrival"]
            if arrival < today:
                raise ValueError("Choose an arrival date today or later.")
            if len(dates) == 2:
                departure = date.fromisoformat(dates[1])
            else:
                nights = (
                    int(duration[1]) - int(duration[2].lower().startswith("day"))
                    if duration else (current["departure"] - current["arrival"]).days
                )
                departure = arrival + timedelta(days=nights)
            if departure <= arrival:
                raise ValueError("Choose a departure after arrival, or ask for at least one night.")
        except OverflowError as exc:
            raise ValueError("Those dates are outside the supported calendar.") from exc
        edits.update(arrival=arrival, departure=departure)
    return edits
