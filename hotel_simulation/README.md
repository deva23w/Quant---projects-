# Azzurro Hotels — Hotel Day Runner (V8)

An autonomous hotel management simulation that runs a hotel for a full day
by polling the Azzurro Hotels interview API and making real-time decisions:
room assignment, cleaning, repairs, guest messages, and handling the
mid-day incident notice.

## What it does

The program connects to the hotel API and, every second, checks for new
events and takes action:

- **Room assignment** — When a guest arrives, it finds a suitable free,
  clean room. It respects room type (guests can get a bigger room, never
  smaller), step-free accessibility (floor 1 only), and guest comment
  hints (quiet, near elevator, family, etc.).
- **Cleaning** — When a guest checks out, the room becomes dirty. The
  program dispatches one of 2 available cleaners (30 min per room) and
  never sends a cleaner into an occupied room.
- **Repairs** — When a guest reports a room problem, the program dispatches
  the single repair person (45 min per job) within 2 hours.
- **Guest messages** — Each message is replied to with topic detection
  (room_problem, noise, refund, safety, etc.) and escalation logic.
  Messages are escalated when a guest wants a refund or a safety issue
  is raised; never promise a refund.
- **Incident notice** — A mid-day notice with a deadline is detected and
  acted on based on its content (dispatching repairs, cleaning, or
  responding to guest issues).

## Tech stack

- **Python 3** — standard library only (`urllib`, `json`, `re`)
- **No external dependencies** — no `pip install` required
- Custom HTTP client with explicit connection diagnostics

## How to run

```
python hotel_runner.py
```

Set the API key as an environment variable first:

**Windows:**
```
set HOTEL_API_KEY=your_api_key_here
```

**macOS/Linux:**
```
export HOTEL_API_KEY=your_api_key_here
```

Make sure a hotel day is running on the Azzurro Hotels interview page
first. The program will detect the running day and start operating
automatically. Press Ctrl+C to stop.

## API

Base: `https://ai-interview.azzurrohotels.com/api/hotel/v1`

Authentication: `Authorization: Bearer YOUR_KEY`

The program uses the following endpoints:

- `GET /status` — check if the day has finished
- `GET /rooms` — current room states
- `GET /bookings` — booking report
- `GET /events?after=ID` — new events
- `POST /assign` — assign a room to a booking
- `POST /clean` — dispatch a cleaner to a room
- `POST /repair` — dispatch the repair person to a room
- `POST /reply` — reply to a guest message
