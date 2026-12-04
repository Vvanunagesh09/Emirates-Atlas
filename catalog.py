"""Illustrative costs and durations for the offline planning demo."""

CITIES = ("Dubai", "Abu Dhabi", "Sharjah")
ORIGINS = (*CITIES, "Hyderabad", "Mumbai", "London")

# Per traveler, round trip. Times are illustrative UAE arrival and departure times.
FLIGHTS = {
    "Hyderabad": (650, "14:00", "18:00"),
    "Mumbai": (700, "13:00", "19:00"),
    "London": (1900, "15:00", "20:00"),
}

# Per room per night. Labels describe where to look for a stay.
STAYS = {
    "Dubai": (("Downtown mid-range stay", 460), ("Al Barsha budget stay", 260)),
    "Abu Dhabi": (("Corniche mid-range stay", 420), ("City centre budget stay", 240)),
    "Sharjah": (("Waterfront mid-range stay", 360), ("Central Sharjah budget stay", 190)),
}

INTERESTS = ("Culture", "Food", "Nature", "Family")

# Name, matching interests, cost per traveler, visit duration in minutes.
ACTIVITIES = {
    "Dubai": (
        ("Al Shindagha Museum", ("Culture", "Family"), 50, 120),
        ("Old Dubai food tasting", ("Food",), 95, 120),
        ("Dubai Creek waterfront walk", ("Nature", "Culture", "Family"), 0, 90),
        ("Al Fahidi neighbourhood walk", ("Culture",), 0, 90),
        ("Explore the Spice Souk", ("Food", "Culture"), 0, 75),
    ),
    "Abu Dhabi": (
        ("Louvre Abu Dhabi", ("Culture", "Family"), 65, 150),
        ("Mina market tasting", ("Food",), 85, 105),
        ("Corniche waterfront walk", ("Nature", "Family"), 0, 90),
        ("Visit Heritage Village", ("Culture", "Family"), 0, 90),
        ("Explore Mina markets", ("Food", "Culture"), 0, 75),
    ),
    "Sharjah": (
        ("Sharjah Museum of Islamic Civilization", ("Culture", "Family"), 15, 120),
        ("Al Majaz food tasting", ("Food",), 70, 105),
        ("Al Majaz waterfront walk", ("Nature", "Family"), 0, 90),
        ("Heart of Sharjah heritage walk", ("Culture",), 0, 90),
        ("Explore Souq Al Jubail", ("Food", "Culture"), 0, 75),
    ),
}

# Per group per direction, with illustrative point-to-point durations.
TRANSFERS = {
    frozenset(("Dubai", "Abu Dhabi")): (150, 105),
    frozenset(("Dubai", "Sharjah")): (65, 60),
    frozenset(("Abu Dhabi", "Sharjah")): (175, 135),
}

LOCAL_TRANSPORT_PER_DAY = 40
MEALS_PER_PERSON_PER_DAY = 65
