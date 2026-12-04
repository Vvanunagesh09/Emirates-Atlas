"""Interactive UAE travel planner with a 3D itinerary preview."""

import base64
import json
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from catalog import CITIES, INTERESTS, ORIGINS
from planner import TripPlan, TripRequest, plan_trip
from trip_prompt import parse_brief

APP_DIR = Path(__file__).resolve().parent
FIELD_LABELS = {
    "origin": "starting city", "base": "base city", "day_trips": "day trips",
    "arrival": "arrival", "departure": "departure", "travelers": "travelers",
    "budget": "budget", "interests": "interests",
}
def aed(amount: int) -> str:
    return f"AED {amount:,}"


def trim_day_trips() -> None:
    st.session_state.day_trips = [
        city for city in st.session_state.day_trips if city != st.session_state.base
    ]


def apply_brief(text: str | None = None) -> None:
    if text is None:
        text = st.session_state.trip_brief or "4 nights in Dubai with an Abu Dhabi day trip"
    try:
        edits = parse_brief(text, st.session_state, date.today())
        if not edits:
            raise ValueError("Try a supported city, a duration such as “7 nights”, or an AED budget.")
    except ValueError as error:
        st.session_state.brief_feedback = (False, str(error))
        return
    st.session_state.update(edits)
    trim_day_trips()
    changed = [FIELD_LABELS[field] for field in edits]
    st.session_state.brief_feedback = (True, f"Applied to your plan: {', '.join(changed)}.")


def toggle_stop(city: str) -> None:
    stops = list(st.session_state.day_trips)
    if city in stops:
        stops.remove(city)
    else:
        stops.append(city)
    st.session_state.day_trips = stops


@st.cache_data
def image_styles() -> str:
    rules = []
    for city in ("dubai", "abu-dhabi", "sharjah"):
        encoded = base64.b64encode((APP_DIR / "assets" / f"{city}.webp").read_bytes()).decode()
        rules.append(f"--{city}:url(data:image/webp;base64,{encoded})")
    return "<style>:root{" + ";".join(rules) + "}</style>"


def render_cover() -> None:
    with st.container(key="atlas_cover"):
        st.html('<nav class="atlas-nav"><strong>✧ Emirates Atlas</strong><div><a href="#trip-planner">Trip planner</a><a href="#itinerary">Itinerary</a></div></nav>')
        st.html('<h1 id="trip-planner">Where in the UAE<br>will you go?</h1>')
        with st.form("atlas_request", border=False):
            entry, action = st.columns([4, 1])
            entry.text_input("Describe your trip", placeholder="4 nights in Dubai with an Abu Dhabi day trip", key="trip_brief", label_visibility="collapsed")
            action.form_submit_button("Plan my trip", type="primary", on_click=apply_brief)
    if "brief_feedback" in st.session_state:
        success, message = st.session_state.brief_feedback
        (st.success if success else st.warning)(message)


def render_explore() -> None:
    left, right = st.columns([1, 1.2])
    base = st.session_state.base
    with left:
        st.header("Explore the Emirates", anchor=False)
        cards = st.columns(2)
        for card, city in zip(cards, (c for c in CITIES if c != base)):
            key = city.lower().replace(" ", "-")
            selected = city in st.session_state.day_trips
            with card.container(key=f"card_{key}"):
                st.button(f"{city}  {'✓' if selected else '+'}", key=f"toggle_{key}", on_click=toggle_stop, args=(city,), help=f"{'Remove' if selected else 'Add'} {city} day trip")
    with right:
        arrival, departure = st.session_state.arrival, st.session_state.departure
        full_days = max(0, (departure - arrival).days - 1) if arrival and departure else 0
        stops = st.session_state.day_trips[:full_days]
        scene = (APP_DIR / "route_scene.html").read_text(encoding="utf-8")
        route = json.dumps({"base": base, "stops": stops})
        st.iframe(scene.replace("__TRIP_JSON__", route), height=370, alt="Interactive 3D map of your UAE trip")


def render_specialists(trip: TripRequest, plan: TripPlan) -> None:
    flights = (
        f"{trip.origin} to Dubai and back · {aed(plan.flight.cost)}"
        if plan.flight else "Ground travel only for this UAE departure."
    )
    visit_count = sum(day.visit is not None for day in plan.days)
    remaining = plan.remaining
    budget_result = f"{aed(remaining)} remaining" if remaining >= 0 else f"{aed(-remaining)} over budget"
    outcomes = (
        ("Flights", flights),
        ("Stay", f"{plan.stay.name} · {plan.stay.nights} nights · {aed(plan.stay.cost)}"),
        ("Transport", f"Local travel and transfers · {aed(plan.transport.cost)}"),
        ("Activities", f"{visit_count} suggested visits across {len({day.city for day in plan.days})} emirate(s)"),
        ("Budget", budget_result),
    )
    for title, result in outcomes:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(result)


def render_plan(trip: TripRequest, plan: TripPlan) -> None:
    st.header(f"{trip.days} days in the UAE", anchor=False)
    travelers_label = "traveler" if trip.travelers == 1 else "travelers"
    st.caption(f"Based in {trip.base} · {trip.travelers} {travelers_label} · {trip.arrival:%d %b} to {trip.departure:%d %b %Y}")
    total, limit, balance = st.columns(3)
    total.metric("Estimated trip cost", aed(plan.total))
    limit.metric("Trip budget", aed(trip.budget))
    balance.metric(
        "Budget remaining" if plan.remaining >= 0 else "Over budget",
        aed(abs(plan.remaining)),
    )
    if plan.remaining < 0:
        st.warning(f"The lowest-cost version found is {aed(-plan.remaining)} over budget. Try fewer nights or day trips, or increase the budget.")

    itinerary, costs, specialists = st.tabs(["Itinerary", "Budget breakdown", "Planning team"])
    with itinerary:
        flexible_days = sum(day.visit is None for day in plan.days)
        if flexible_days:
            st.caption(f"{flexible_days} flexible day(s) for rest or activities you choose.")
        first_day = 0
        last_day = len(plan.days)
        if last_day > 14:
            first_day = st.selectbox(
                "Itinerary days",
                range(0, last_day, 7),
                format_func=lambda start: f"Days {start + 1}–{min(start + 7, len(plan.days))}",
            )
            last_day = min(first_day + 7, last_day)
        for index, day in enumerate(plan.days[first_day:last_day], start=first_day + 1):
            with st.expander(
                f"Day {index} · {day.date:%a %d %b} · {day.city}",
                expanded=index == first_day + 1,
            ):
                for time, event in day.schedule:
                    st.markdown(f"**{time}** · {event}")
        with st.expander("Flights, stay and ground transport"):
            if plan.flight:
                st.write(f"Sample round-trip flights between {trip.origin} and Dubai · {aed(plan.flight.cost)} for the group.")
            else:
                st.write("This trip starts in the UAE. The planner used ground transport.")
            st.write(f"{plan.stay.name} · {plan.stay.rooms} room(s) × {plan.stay.nights} night(s) × {aed(plan.stay.nightly_rate)}")
            st.write(f"Airport transfers {aed(plan.transport.airport_cost)} · Base-city transfers {aed(plan.transport.city_transfer_cost)}")
            st.write(f"Day-trip transfers {aed(plan.transport.day_trip_cost)} · Local travel {aed(plan.transport.local_cost)}")
    with costs:
        for adjustment in plan.adjustments:
            st.info(adjustment)
        breakdown = [{"Category": category, "Cost (AED)": cost} for category, cost in plan.costs.items()]
        st.bar_chart(breakdown, x="Category", y="Cost (AED)", color="#51c7bd", sort=False)
        st.dataframe(breakdown, hide_index=True)
    with specialists:
        render_specialists(trip, plan)
    st.caption("Sample prices, routes, and times. Check venue hours and availability before travel.")


def set_departure(new_date: date) -> None:
    st.session_state["departure"] = new_date


def render_itinerary(request: TripRequest) -> None:
    if request.nights < 1:
        st.error("Choose a departure date after arrival.")
        return

    available_days = request.days - 2
    included = request.day_trips[:available_days]
    omitted = request.day_trips[available_days:]
    if omitted:
        day_label = "full sightseeing day" if available_days == 1 else "full sightseeing days"
        st.warning(
            f"Your dates leave {available_days} {day_label} between arrival and departure. "
            f"The current itinerary leaves out {', '.join(omitted)}."
        )
        new_departure = request.departure + timedelta(days=len(omitted))
        st.button(
            f"Move departure to {new_departure:%d %b %Y} to fit all stops",
            on_click=set_departure,
            args=(new_departure,),
        )
    trip = replace(request, day_trips=included)
    render_plan(trip, plan_trip(trip))


def main() -> None:
    st.set_page_config(page_title="Emirates Atlas | UAE travel planner", layout="wide")
    st.html(APP_DIR / "dashboard.css")
    st.html(image_styles())
    today = date.today()
    defaults = {
        "origin": "Hyderabad", "base": "Dubai", "day_trips": ["Abu Dhabi"],
        "arrival": today + timedelta(days=30), "departure": today + timedelta(days=32),
        "travelers": 1, "budget": 2200, "interests": ["Culture", "Food"],
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default

    render_cover()
    render_explore()
    st.html('<div id="itinerary"></div>')
    form_column, plan_column = st.columns([4, 7], gap="large")
    with form_column:
        with st.expander("Edit trip details", expanded=True):
            origin_column, base_column = st.columns(2)
            origin = origin_column.selectbox("Starting city", options=ORIGINS, index=None, key="origin")
            base = base_column.selectbox(
                "Base city", options=CITIES, index=None, key="base", on_change=trim_day_trips,
                help="All overnight stays are in this city.",
            )
            day_trip_options = [city for city in CITIES if city != base]
            day_trips = st.multiselect(
                "Day trips", day_trip_options, key="day_trips",
                help="Choose one emirate per full day in the order you want to visit.",
            )
            arrival_column, departure_column = st.columns(2)
            arrival = arrival_column.date_input("Arrival date", value=None, min_value=today, key="arrival")
            departure = departure_column.date_input("Departure date", value=None, min_value=today, key="departure")
            traveler_column, budget_column = st.columns(2)
            travelers = traveler_column.number_input("Travelers", 1, 8, value=None, key="travelers")
            budget = budget_column.number_input("Total budget (AED)", min_value=1, value=None, step=50, key="budget")
            interests = st.multiselect("Interests", INTERESTS, key="interests")

    with plan_column:
        if None in (origin, base, arrival, departure, travelers, budget):
            st.info("Choose your cities, travel dates, traveler count, and budget to see your itinerary.")
        else:
            render_itinerary(TripRequest(
                origin, base, tuple(day_trips), arrival, departure, travelers, budget, tuple(interests),
            ))


if __name__ == "__main__":
    main()
