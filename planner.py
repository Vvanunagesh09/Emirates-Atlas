"""Coordinate flight, accommodation, transport, and activity specialists."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TypedDict

from catalog import (
    ACTIVITIES,
    CITIES,
    FLIGHTS,
    INTERESTS,
    LOCAL_TRANSPORT_PER_DAY,
    MEALS_PER_PERSON_PER_DAY,
    ORIGINS,
    STAYS,
    TRANSFERS,
)

try:
    from langgraph.graph import END, START, StateGraph
except ModuleNotFoundError as error:
    if error.name != "langgraph":
        raise
    StateGraph = None


@dataclass(frozen=True)
class TripRequest:
    origin: str
    base: str
    day_trips: tuple[str, ...]
    arrival: date
    departure: date
    travelers: int
    budget: int
    interests: tuple[str, ...]

    @property
    def nights(self) -> int:
        return (self.departure - self.arrival).days

    @property
    def days(self) -> int:
        return self.nights + 1

    def validate(self) -> None:
        if self.origin not in ORIGINS or self.base not in CITIES:
            raise ValueError("Choose a supported origin and a UAE base city.")
        if self.nights < 1:
            raise ValueError("Choose a departure date after arrival.")
        allowed_stops = set(CITIES) - {self.base}
        if not set(self.day_trips) <= allowed_stops or len(set(self.day_trips)) != len(self.day_trips):
            raise ValueError("Choose distinct day trips outside your base city.")
        if len(self.day_trips) > self.days - 2:
            raise ValueError("Allow one full day between arrival and departure for each day trip.")
        if not 1 <= self.travelers <= 8 or self.budget <= 0:
            raise ValueError("Enter 1 to 8 travelers and a positive budget.")
        if not set(self.interests) <= set(INTERESTS):
            raise ValueError("Choose from the listed trip interests.")


@dataclass(frozen=True)
class Flight:
    cost: int
    arrival: str
    departure: str


@dataclass(frozen=True)
class Stay:
    name: str
    nightly_rate: int
    rooms: int
    nights: int

    @property
    def cost(self) -> int:
        return self.nightly_rate * self.rooms * self.nights


@dataclass(frozen=True)
class Transport:
    airport_cost: int
    city_transfer_cost: int
    day_trip_cost: int
    local_cost: int

    @property
    def cost(self) -> int:
        return self.airport_cost + self.city_transfer_cost + self.day_trip_cost + self.local_cost


@dataclass(frozen=True)
class Visit:
    name: str
    city: str
    cost: int
    duration: int


@dataclass(frozen=True)
class Day:
    date: date
    city: str
    schedule: tuple[tuple[str, str], ...]
    visit: Visit | None


@dataclass(frozen=True)
class TripPlan:
    days: tuple[Day, ...]
    stay: Stay
    flight: Flight | None
    transport: Transport
    costs: dict[str, int]
    budget: int
    adjustments: tuple[str, ...]

    @property
    def total(self) -> int:
        return sum(self.costs.values())

    @property
    def remaining(self) -> int:
        return self.budget - self.total


class PlanningState(TypedDict, total=False):
    request: TripRequest
    flight: Flight | None
    stays: tuple[Stay, ...]
    transport: Transport
    visits: tuple[Visit | None, ...]
    free_visits: tuple[Visit | None, ...]
    plan: TripPlan


def flight_agent(state: PlanningState) -> PlanningState:
    trip = state["request"]
    if trip.origin in CITIES:
        return {"flight": None}
    cost, arrival, departure = FLIGHTS[trip.origin]
    return {"flight": Flight(cost * trip.travelers, arrival, departure)}


def accommodation_agent(state: PlanningState) -> PlanningState:
    trip = state["request"]
    rooms = (trip.travelers + 1) // 2
    return {"stays": tuple(Stay(name, rate, rooms, trip.nights) for name, rate in STAYS[trip.base])}


def transfer(origin: str, destination: str) -> tuple[int, int]:
    if origin == destination:
        return 0, 0
    return TRANSFERS[frozenset((origin, destination))]


def transport_agent(state: PlanningState) -> PlanningState:
    trip = state["request"]
    gateway = trip.origin if trip.origin in CITIES else "Dubai"
    vehicles = (trip.travelers + 3) // 4
    day_trip_cost = sum(transfer(trip.base, city)[0] for city in trip.day_trips)
    return {
        "transport": Transport(
            airport_cost=120 * vehicles if trip.origin in FLIGHTS else 0,
            city_transfer_cost=2 * vehicles * transfer(gateway, trip.base)[0],
            day_trip_cost=2 * vehicles * day_trip_cost,
            local_cost=LOCAL_TRANSPORT_PER_DAY * trip.days * vehicles,
        )
    }


def itinerary_cities(trip: TripRequest) -> tuple[str, ...]:
    cities = [trip.base] * trip.days
    # Space excursions across the full days while preserving the selected order.
    for index, city in enumerate(trip.day_trips, start=1):
        day_index = index * (trip.days - 1) // (len(trip.day_trips) + 1)
        cities[day_index] = city
    return tuple(cities)


def plan_visits(trip: TripRequest, free_only: bool) -> tuple[Visit | None, ...]:
    interests = set(trip.interests)
    used = set()
    visits = []
    for index, city in enumerate(itinerary_cities(trip)):
        duration_limit = 90 if index in (0, trip.days - 1) else 150
        options = [
            activity for activity in ACTIVITIES[city]
            if activity[0] not in used and activity[3] <= duration_limit
            and (activity[2] == 0 or not free_only)
        ]
        if not options:
            visits.append(None)
            continue
        name, _, cost, duration = max(options, key=lambda option: len(interests.intersection(option[1])))
        visits.append(Visit(name, city, cost * trip.travelers, duration))
        used.add(name)
    return tuple(visits)


def activity_agent(state: PlanningState) -> PlanningState:
    trip = state["request"]
    return {"visits": plan_visits(trip, False), "free_visits": plan_visits(trip, True)}


def clock(minutes: int) -> str:
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}"


def minute_of_day(value: str) -> int:
    hours, minutes = map(int, value.split(":"))
    return hours * 60 + minutes


def build_schedule(trip: TripRequest, flight: Flight | None, visits: tuple[Visit | None, ...]) -> tuple[Day, ...]:
    days = []
    gateway = "Dubai" if flight else trip.origin
    commute = transfer(gateway, trip.base)[1]
    for index, (city, visit) in enumerate(zip(itinerary_cities(trip), visits, strict=True)):
        if index == 0:
            arrival = minute_of_day(flight.arrival) if flight else 12 * 60
            start = arrival + commute + (150 if flight else 90)
            origin_event = "Arrive at Dubai airport" if flight else f"Start from {trip.origin}"
            schedule = [(clock(arrival), origin_event), (clock(start - 30), f"Check in in {city}")]
        elif index == trip.days - 1:
            start = 9 * 60
            schedule = []
        elif city != trip.base:
            start = 9 * 60 + transfer(trip.base, city)[1] + 30
            schedule = [("09:00", f"Leave {trip.base} for {city}")]
        else:
            start = 10 * 60
            schedule = []

        label = f"{visit.name} · {visit.duration} min" if visit else f"Flexible time in {city}"
        schedule.append((clock(start), label))

        if index == trip.days - 1:
            schedule.append(("11:00", "Check out"))
            if flight:
                airport_transfer = 60 + commute
                leave_at = minute_of_day(flight.departure) - 180 - airport_transfer
                schedule.extend([(clock(leave_at), "Leave for Dubai airport"), (flight.departure, "Depart Dubai")])
            else:
                schedule.append(("13:00", f"Return to {trip.origin}"))
        elif city != trip.base:
            schedule.append(("15:30", f"Return to {trip.base}"))
        days.append(Day(trip.arrival + timedelta(days=index), city, tuple(schedule), visit))
    return tuple(days)


def budget_agent(state: PlanningState) -> PlanningState:
    trip = state["request"]
    flight = state["flight"]
    transport = state["transport"]
    preferred_stay, budget_stay = state["stays"]
    visits = state["visits"]
    stay = preferred_stay
    adjustments = []
    costs = {
        "Flights": flight.cost if flight else 0,
        "Stay": stay.cost,
        "Ground transport": transport.cost,
        "Activities": sum(visit.cost for visit in visits if visit),
        "Meals": MEALS_PER_PERSON_PER_DAY * trip.days * trip.travelers,
    }
    if sum(costs.values()) > trip.budget:
        stay = budget_stay
        adjustments.append(f"Switched to {stay.name} and saved AED {preferred_stay.cost - stay.cost:,}.")
        costs["Stay"] = stay.cost
    if sum(costs.values()) > trip.budget and costs["Activities"] > 0:
        visits = state["free_visits"]
        adjustments.append(f"Swapped paid visits for free time or free activities, saving AED {costs['Activities']:,}.")
        costs["Activities"] = 0
    return {
        "plan": TripPlan(build_schedule(trip, flight, visits), stay, flight, transport, costs, trip.budget, tuple(adjustments)),
    }


SEARCH_AGENTS = (flight_agent, accommodation_agent, transport_agent)


def compile_graph():
    graph = StateGraph(PlanningState)
    for agent in SEARCH_AGENTS:
        graph.add_node(agent.__name__, agent)
        graph.add_edge(START, agent.__name__)
    graph.add_node("activity_agent", activity_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.add_edge([agent.__name__ for agent in SEARCH_AGENTS], "activity_agent")
    graph.add_edge("activity_agent", "budget_agent")
    graph.add_edge("budget_agent", END)
    return graph.compile()


GRAPH = compile_graph() if StateGraph is not None else None


def plan_trip(trip: TripRequest) -> TripPlan:
    trip.validate()
    state: PlanningState = {"request": trip}
    if GRAPH is not None:
        return GRAPH.invoke(state)["plan"]
    with ThreadPoolExecutor(max_workers=len(SEARCH_AGENTS)) as pool:
        tasks = [pool.submit(agent, state) for agent in SEARCH_AGENTS]
        results = [task.result() for task in tasks]
    for result in results:
        state.update(result)
    state.update(activity_agent(state))
    return budget_agent(state)["plan"]
