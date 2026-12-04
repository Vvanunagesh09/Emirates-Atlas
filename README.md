# Emirates Atlas

Emirates Atlas is an interactive UAE travel planner for Dubai, Abu Dhabi, and Sharjah. Enter a trip description or edit the trip details directly to build a day-by-day itinerary, explore the route in 3D, and see the estimated group cost in AED.

## 🌐 Live Demo

🚀 **Explore Emirates Atlas:** [Launch UAE Travel Planner](https://emirates-atlas.streamlit.app/)

Try the live application and explore personalized UAE travel itineraries.

- Start from a supported UAE city or an international origin and choose a base city and optional day trips.
- Add or remove destinations using the illustrated cards. The route and itinerary update together.
- View the itinerary, the budget breakdown, and the results from each specialist in the Planning team tab.
- Open the app without a visitor account or API key.

## Screenshots

### Homepage

![Emirates Atlas homepage with the Dubai skyline and trip prompt](docs/screenshots/homepage.webp)

### Interactive route

![Destination cards, 3D route from Dubai to Abu Dhabi, and estimated trip cost](docs/screenshots/route-map.webp)

<details>
<summary>Trip details, daily itinerary, budget and planning team</summary>

#### Trip details

![Editable trip details next to the five-day plan and AED budget](docs/screenshots/trip-details.webp)

#### Daily itinerary

![Day-by-day schedule with Dubai and Abu Dhabi stops](docs/screenshots/daily-itinerary.webp)

#### Budget breakdown

![AED cost chart with the savings from switching accommodation and activities](docs/screenshots/budget-breakdown.webp)

#### Planning team

![The estimated flights, stay, transport, activities, and budget results](docs/screenshots/planning-team.webp)

</details>

## Run locally

Open a terminal in the folder containing `app.py`. Use Python 3.12 or later.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit.

## Try a trip

Paste this example into the trip prompt, then choose **Plan my trip**.

> 4 nights in Dubai from Hyderabad for 2 travelers with an Abu Dhabi day trip and a budget of AED 6,000. Food and culture.

You can adjust the result in **Edit trip details**. Enter exact dates as `YYYY-MM-DD`. Trips need at least one night. Each intercity day trip needs a full day between arrival and departure. If a stop does not fit, the planner shows the stops it can accommodate and offers a later departure.

## Planning workflow

```mermaid
flowchart TD
    A["Trip prompt, form, or destination cards"] --> B["Build and validate TripRequest"]
    B --> C["Flights"]
    B --> D["Accommodation"]
    B --> E["Ground transport"]
    C --> F["Combine results and select activities"]
    D --> F
    E --> F
    F --> G["Check budget and build daily schedule"]
    G --> H["Itinerary, budget and Planning team"]
    B --> I["3D route preview"]
```

The flight, accommodation, and transport specialists run in parallel. The activity step uses the trip dates, destination order, and interests to select visits. The budget step evaluates the group estimate and builds the schedule using the selected stay and activities. The 3D preview uses the base city and day trips that fit the current dates.

| Specialist | What it contributes |
| --- | --- |
| Flights | Sample round-trip fare and timing for supported international origins |
| Accommodation | Preferred and lower-cost stays in the base city, priced by rooms and nights |
| Transport | Estimated airport, city, and day-trip transfers |
| Activities | Suggested visits and free alternatives for the available days |
| Budget | Total for airfare, stay, transport, activities, and meals, with any savings or shortfall |

### Budget decision flow

```mermaid
flowchart TD
    A["Total the preferred plan"] --> B{"Within budget?"}
    B -->|Yes| E["Show estimated total and balance"]
    B -->|No| C["Try a lower-cost stay"]
    C --> D{"Still over budget and paid visits included?"}
    D -->|Yes| F["Switch to free activities or flexible time"]
    D -->|No| E
    F --> E
```

The planner shows the shortfall if the estimate remains over budget after the available adjustments.

## Project files

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit UI, trip form, destination cards, and results |
| `trip_prompt.py` | Extracts supported trip details from plain language using local rules |
| `planner.py` | Trip models, specialist functions, budget adjustments, and schedule building |
| `catalog.py` | Supported locations, example activities, sample prices, and estimated travel times |
| `route_scene.html` | Interactive 3D route with rotate and reset controls |
| `dashboard.css` and `assets/` | Page styling and the Dubai, Abu Dhabi, and Sharjah images |
| `.streamlit/config.toml` | Streamlit theme and app settings |
| `requirements.txt` and `.gitignore` | Runtime dependencies and Git exclusions |

The default install runs the specialist functions through Python's thread pool. To use the optional LangGraph workflow locally, install `langgraph` in the same environment and restart the app. The base deployment uses `requirements.txt`.

## Upload to GitHub and deploy

1. Extract the ZIP. Open the inner `Emirates-Atlas` folder and upload its **contents**, including `.streamlit/` and `.gitignore`, so `app.py` and `requirements.txt` are at the repository root.
2. In Streamlit Community Cloud, create an app from your GitHub repository and select the branch you uploaded.
3. Set the main file path to `app.py`, select Python 3.12 or later if choosing a runtime, and deploy.
4. Open the deployed URL and check the trip prompt, destination cards, and 3D map.

<details>
<summary>Streamlit deployment menu</summary>

![Streamlit deployment menu showing the Community Cloud option](docs/screenshots/deployment-dialog.webp)

</details>

[Streamlit Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Scope and attribution

Emirates Atlas uses rule-based specialists and a sample travel catalog. Prices, travel times, and schedules are estimates. The map illustrates route connections, and days beyond the activity catalog can include flexible time. The destination images are AI-generated illustrations.

Workflow inspiration comes from [OpenAI Agents Travel Graph](https://github.com/BjornMelin/openai-agents-travel-graph).
