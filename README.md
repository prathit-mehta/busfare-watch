# BusFare Watch — Manual Fare Submission MVP

A small FastAPI + SQLite app where people submit bus fares they have seen. It stores observations and displays recent submissions with route/date filters.

## What works
- Submit origin, destination, travel date, operator, bus type and fare.
- Optionally record departure time, source, fare-page URL and notes.
- Save submissions in SQLite.
- View recent submissions and filter by origin, destination and travel date.
- JSON API endpoints for submissions, routes, and fare history.

## What this version does not do
- It does not connect to RedBus or fetch live fares.
- It does not run automatic checks every 3 hours.
- It does not book tickets, process payments, verify fares, or send alerts.
- There are no user accounts, moderation tools, or spam controls yet.

All displayed fares are user-submitted observations. A fare may change and may exclude taxes, convenience fees or coupon discounts.

## Run locally

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

API docs: http://127.0.0.1:8000/docs

## API examples

Submit a fare:

```bash
curl -X POST http://127.0.0.1:8000/api/fares \\
  -H "Content-Type: application/json" \\
  -d '{
    "origin": "Pune",
    "destination": "Bengaluru",
    "travel_date": "2027-01-15",
    "operator": "Example Travels",
    "bus_type": "AC Sleeper",
    "departure_time": "21:30",
    "fare": 850,
    "source_name": "RedBus"
  }'
```

List submissions:

```bash
curl "http://127.0.0.1:8000/api/fares?origin=Pune&destination=Bengaluru"
```

Fare history for a route and date:

```bash
curl "http://127.0.0.1:8000/api/history?origin=Pune&destination=Bengaluru&travel_date=2027-01-15"
```

## Before making this public
Add user authentication or abuse controls, rate limiting, input moderation, a privacy notice, a retention policy, and production hosting with HTTPS and persistent database backups. Decide how to handle duplicate or inaccurate submissions. Do not imply that community-submitted prices are official or live RedBus quotes.


## Phone installation (after deployment)

1. Open the deployed HTTPS website in Chrome on Android.
2. Open Chrome's menu (⋮).
3. Tap **Install app** or **Add to Home screen**.
4. Launch BusFare Watch from your home screen.

The app shell can load offline after the first visit; submitting and loading fares still requires an internet connection.

## Deploy online with Render

This project includes `render.yaml` for a Render web service with a persistent disk for SQLite. The persistent disk is important: without persistent storage, submitted fares can be lost when the service restarts or redeploys. Render hosting and persistent storage may incur charges; check the current price before confirming deployment.

1. Create a GitHub account if you do not have one.
2. Upload this project folder to a new GitHub repository.
3. In Render, choose **New + → Blueprint** and connect that repository.
4. Review the service and disk pricing, then deploy.
5. Open the HTTPS URL Render gives you on your Android phone and install it from Chrome.

You must create and connect your own hosting account. This project package does not publish itself or create an account automatically.
