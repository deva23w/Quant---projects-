#!/usr/bin/env python3
"""
AZZURRO HOTELS — HotelRunner V9
Autonomous hotel-day runner for the Azzurro Hotels interview simulation.

Usage (Windows PowerShell):
        $env:HOTEL_API_KEY="YOUR_KEY"
    py hotel_runner.py

Usage (macOS/Linux):
        export HOTEL_API_KEY="YOUR_KEY"
    python3 hotel_runner.py

Start the practice/final day in the assessment page first, then start this program.
The API key is read from the environment and is never written to disk.
"""

from __future__ import annotations

import os
import re
import sys
import time
import json
import logging
from collections import deque
from datetime import datetime
from typing import Any, Optional

import urllib.error
import urllib.request
from getpass import getpass

BASE = "https://ai-interview.azzurrohotels.com/api/hotel/v1"
API_KEY = os.getenv("HOTEL_API_KEY", "").strip()
POLL_SECONDS = 1.0
ROOM_REFRESH_SECONDS = 3.0
BOOKING_REFRESH_SECONDS = 20.0
REQUEST_TIMEOUT = 8
MAX_RETRIES = 2

TYPE_RANK = {"single": 0, "double": 1, "family": 2}
VALID_TOPICS = {
    "room_problem", "noise", "late_arrival", "early_checkin",
    "refund", "lost_property", "safety", "question"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(),
              logging.FileHandler("hotel_runner.log", encoding="utf-8")],
)
log = logging.getLogger("hotelrunner")


class HotelAPI:
    """Small standard-library HTTP client with explicit connection diagnostics."""

    def __init__(self, key: str):
        self.key = key
        self._last_409_log = {}
        self._last_call = 0.0

    def request(self, method: str, path: str, body: Optional[dict] = None,
                params: Optional[dict] = None) -> Optional[dict]:
        url = BASE + path
        if params:
            from urllib.parse import urlencode
            url += "?" + urlencode(params)

        payload = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method=method)
        req.add_header("Authorization", f"Bearer {self.key}")
        req.add_header("Accept", "application/json")
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "AzzurroHotelRunner/2.1")

        for attempt in range(MAX_RETRIES + 1):
            # Stay under 5 requests per second.
            time.sleep(max(0.0, self._last_call + 0.22 - time.monotonic()))
            self._last_call = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
                    raw = response.read()
                    if not raw:
                        return {"ok": True}
                    try:
                        parsed = json.loads(raw.decode("utf-8"))
                        return parsed if isinstance(parsed, dict) else {"data": parsed}
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        log.error("%s %s returned non-JSON response: %s",
                                  method, path, raw[:300].decode("utf-8", "replace"))
                        return None

            except urllib.error.HTTPError as exc:
                detail = exc.read(1000).decode("utf-8", "replace")
                if exc.code == 409:
                    # The assessment API can use 409 when no day is active,
                    # or when an action is not currently valid.
                    if path == "/status":
                        now = time.monotonic()
                        if now - self._last_409_log.get(path, 0.0) >= 10.0:
                            log.warning(
                                "CONNECTION REACHED, BUT NO ACTIVE HOTEL DAY (HTTP 409). "
                                "Open the assessment page and click Start practice day "
                                "or Start final run. The program will keep checking."
                            )
                            self._last_409_log[path] = now
                    else:
                        log.error("%s %s rejected (HTTP 409): %s",
                                  method, path, detail or "no response detail")
                    return None
                if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                log.error("%s %s failed: HTTP %s — %s",
                          method, path, exc.code, detail or exc.reason)
                if exc.code in (401, 403):
                    log.error("Authentication failed. Check that HOTEL_API_KEY is the current, unrevoked key.")
                return None

            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt < MAX_RETRIES:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                log.error("Cannot reach hotel API at %s: %s", url, exc)
                log.error("Check internet access, VPN/proxy settings, and the API address.")
                return None

        return None

    def get(self, path: str, params: Optional[dict] = None) -> Optional[dict]:
        return self.request("GET", path, params=params)

    def post(self, path: str, body: dict) -> Optional[dict]:
        return self.request("POST", path, body=body)


def room_number(value: Any) -> Optional[str]:
    if value is None:
        return None
    match = re.search(r"\b(\d{3})\b", str(value))
    return match.group(1) if match else None


def room_type(room: Any) -> str:
    number = room_number(room)
    if not number:
        return "single"
    last = int(number[-1])
    if last in (1, 2):
        return "single"
    if last in (3, 4):
        return "double"
    if last == 5:
        return "family"
    return "single"


def room_floor(room: Any) -> int:
    number = room_number(room)
    return int(number[0]) if number else 0


def hotel_minutes(value: Any) -> Optional[int]:
    """Parse a hotel timestamp such as '2026-01-01T08:30:00' or '08:30'."""
    if value is None:
        return None
    text = str(value)
    match = re.search(r"T?(\d{1,2}):(\d{2})", text)
    if not match:
        return None
    return int(match.group(1)) * 60 + int(match.group(2))


def elapsed_hotel_minutes(start: Any, end: Any) -> Optional[int]:
    a, b = hotel_minutes(start), hotel_minutes(end)
    if a is None or b is None:
        return None
    # Hotel day is a single 06:00–22:00 day; handle midnight defensively.
    return (b - a) % (24 * 60)


def parse_comment(comment: str) -> dict:
    text = (comment or "").lower()
    hints = {
        "step_free": bool(re.search(
            r"\bstep[\s-]?free\b|\bwheelchair\b|\baccessible\b|\bmobility\b|\bstairs\b|"
            r"\bknees?\b|\bhip\b|\bcrutch|\bwalking (stick|frame)\b|\bwalker\b|"
            r"\bsteps\b|\bclimb|\bankle\b|\bbroken (leg|foot)\b|\bfrail\b|\bpram\b|\bstroller\b|"
            r"\bground[- ]level\b|\b(can'?t|cannot) walk\b", text
        )),
        "quiet": bool(re.search(r"\bquiet\b|\bnoise[- ]sensitive\b", text)),
        "near_lift": bool(re.search(r"\bnear (the )?(lift|elevator)\b", text)),
        "ground_floor": bool(re.search(
            r"\bground floor\b|\bfirst floor\b|\bfloor 1\b", text
        )),
        "high_floor": bool(re.search(r"\b(high|higher|upper) floor\b", text)),
        "floor": next(iter(re.findall(r"\bfloor ([1-4])\b", text)), None),
        "room": next(iter(re.findall(r"\broom ([1-4]0[1-5])\b", text)), None),
        "top_floor": bool(re.search(r"\btop floor\b|\bhighest floor\b", text)),
        "family": bool(re.search(r"\bfamily\b|\bkids\b|\bchildren\b|\bchild\b", text)),
        "double": bool(re.search(r"\btwo (people|guests|adults)\b|\bcouple\b", text)),
    }
    limit = re.search(r"\b(?:nothing|not|no) (?:above|higher than) (?:the )?"
                      r"(first|second|third|1st|2nd|3rd)\b", text)
    hints["max_floor"] = ({"first": 1, "1st": 1, "second": 2, "2nd": 2}.get(limit.group(1), 3)
                          if limit else None)
    return hints


def choose_room(rooms: list, booking: dict) -> Optional[str]:
    requested = str(booking.get("room_type") or "single").lower()
    required_rank = TYPE_RANK.get(requested, 0)
    hints = parse_comment(str(booking.get("comment") or ""))
    step_free = bool(booking.get("step_free")) or hints["step_free"]
    children = booking.get("children") or 0

    candidates = []
    for item in rooms:
        room = room_number(item.get("room"))
        if not room:
            continue
        if item.get("occupied_by"):
            continue
        if item.get("clean") is not True:
            continue
        if item.get("cleaner_inside"):
            continue
        actual_type = room_type(room)
        rank = TYPE_RANK[actual_type]
        if rank < required_rank:
            continue
        floor = room_floor(room)
        if step_free and floor != 1:
            continue
        if hints["max_floor"] and floor > hints["max_floor"]:
            continue
        # Do not invent lift locations. Treat proximity as a preference only
        # if the API exposes a relevant field.
        score = 100 - (rank - required_rank) * 15
        if children and actual_type == "family":
            score += 12
        if hints["family"] and actual_type == "family":
            score += 10
        if hints["double"] and actual_type in ("double", "family"):
            score += 5
        if hints["ground_floor"] and floor == 1:
            score += 20
        if hints["top_floor"] and floor == 4:
            score += 10
        if hints["quiet"] and floor in (3, 4):
            score += 3
        if hints["near_lift"]:
            lift_value = str(item.get("near_elevator", item.get("near_lift", ""))).lower()
            if lift_value in ("true", "yes", "1"):
                score += 15
        if hints["high_floor"] and floor >= 3:
            score += 12
        if hints["floor"] and floor == int(hints["floor"]):
            score += 25
        if hints["room"] == room:
            score += 40
        if floor == 1 and not step_free and not hints["ground_floor"]:
            score -= 4
        # Stable tie-break: lowest room number first.
        candidates.append((score, -int(room), room))

    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][2]


def detect_topics(message: str) -> list[str]:
    text = (message or "").lower()
    topics = set()

    if re.search(
        r"\b(refund\w*|money back|return my payment|reimburse\w*|chargeback|"
        r"compensat\w*|overcharged|charged twice)\b", text
    ):
        topics.add("refund")
    if re.search(
        r"\b(fire|smoke|gas leak|gas smell|unsafe|dangerous|injured|injury|"
        r"hurt|bleeding|medical emergency|can't breathe|cannot breathe|"
        r"electric shock|sparks|sparking|exposed wire|water.*electric|emergency|"
        r"slipped|fell over|broken glass|burning|flooding|flooded|allergic|"
        r"chest pain|intruder|break.?in|carbon monoxide)\b", text
    ):
        topics.add("safety")
    if re.search(
        r"\b(broken|leak|mould|mold|smell|odour|odor|stain|not working|"
        r"doesn't work|does not work|fridge|air.?conditioning|a\/c|toilet|"
        r"shower|light|power|heating|cooling|door lock|window|broke|"
        r"stuck|won't (open|close|turn|flush|lock|work)|no (hot )?water|tap|"
        r"tv|wi-?fi|kettle|heater|flooded|flooding)\b", text
    ):
        topics.add("room_problem")
    if re.search(r"\b(noise|noisy|loud|shouting|party|music next door)\b", text):
        topics.add("noise")
    if re.search(r"\b(late arrival|arriving late|running late|delayed arrival|"
                 r"flight (is |was |got )?delayed|get (to you|there|in) (around|at|after))\b", text):
        topics.add("late_arrival")
    if re.search(r"\b(early check.?in|arrive early|check in early|before check.?in)\b", text):
        topics.add("early_checkin")
    if re.search(r"\b(lost|missing|left behind|left my|forgot|misplaced|handed it in)\b", text):
        topics.add("lost_property")
    if re.search(
        r"\b(what time|where is|how do|can you|could you|when does|"
        r"what is|please explain|is there|do you have)\b", text
    ):
        topics.add("question")
    if re.search(r"(no funciona|estropead|averiad|\broto\b|\brota\b|\bfuga\b|sin agua)", text):
        topics.add("room_problem")
    if not topics:
        topics.add("question")
    return [topic for topic in VALID_TOPICS if topic in topics]


def needs_escalation(topics: list[str]) -> bool:
    return "refund" in topics or "safety" in topics


def make_reply(message: str, topics: list[str]) -> str:
    text = (message or "").lower()
    if "room_problem" in topics and re.search(r"no funciona|ducha|estropead|averiad", text):
        return ("Lamentamos el problema en su habitación. He registrado la avería y "
                "he solicitado que mantenimiento vaya a repararla.")
    if "safety" in topics:
        return (
            "Thank you for alerting us. I am escalating this to the duty manager "
            "and arranging an immediate staff response. Please keep a safe distance "
            "from the affected area. We will update you as soon as the team has "
            "checked the situation."
        )
    if "refund" in topics:
        return (
            "I understand your concern. I have escalated your request to the manager "
            "for review. Only the manager can approve a refund, so I cannot promise "
            "an outcome, but the team will follow up with you."
        )
    if "room_problem" in topics:
        return (
            "I'm sorry about the problem in your room. I have logged the issue and "
            "requested maintenance. If there is any immediate risk, please avoid "
            "using the affected item or area and let reception know straight away."
        )
    if "noise" in topics:
        return (
            "I'm sorry for the disturbance. I've logged your report and asked the "
            "team to investigate and address the noise. Please let us know if it "
            "continues."
        )
    if "lost_property" in topics:
        return (
            "Thank you for reporting this. I've recorded the details for the team "
            "to check lost property. Please share a description and where you last "
            "remember seeing the item if you have not already."
        )
    if "late_arrival" in topics:
        return (
            "Thank you for letting us know. I've noted your updated arrival time. "
            "Please contact reception if your plans change again."
        )
    if "early_checkin" in topics:
        return (
            "Thank you for asking. Early check-in depends on room availability and "
            "housekeeping status. The team will check and confirm what is possible."
        )
    if "question" in topics:
        return (
            "Thank you for your message. I've received your question and the team "
            "will check the relevant details and get back to you."
        )
    return "Thank you for your message. I've logged it and the team will follow up."


class HotelRunner:
    def __init__(self, api: HotelAPI):
        self.api = api
        self.rooms: list[dict] = []
        self.bookings: dict[str, dict] = {}
        self.last_event_id = 0
        self.last_room_refresh = 0.0
        self.last_booking_refresh = 0.0
        self.last_hotel_time = None

        self.clean_queue = deque()       # dict: room, queued_at
        self.repair_queue = deque()      # dict: room, queued_at
        self.cleaning = set()            # rooms with accepted clean action
        self.repairing = set()           # rooms with accepted repair action
        self.replied = set()             # message IDs successfully replied to
        self.notice_ids = set()
        self.processed_events = set()
        self.waiting = {}                # booking_id: arrival info, not yet roomed
        self.assigned = set()            # booking_ids that have a room
        self.reserved = set()            # rooms a notice needs empty and clean
        self.reserve_deadline = None
        self.raw_bookings = {}
        self.reminded = set()
        self.hold_minutes = 60
        self.overrides = {}              # booking_id: fields newer than the report
        self.reply_tries = {}
        self.started = time.time()
        self.pending_replies = {}        # message_id: event data awaiting retry
        self.repair_blocked = False      # True when API says repair person is busy (409)

    def update_time(self, payload: Optional[dict]):
        if payload and payload.get("hotel_time") is not None:
            self.last_hotel_time = payload["hotel_time"]

    def refresh_rooms(self, force=False):
        now = time.monotonic()
        if not force and now - self.last_room_refresh < ROOM_REFRESH_SECONDS:
            return
        data = self.api.get("/rooms")
        self.last_room_refresh = now
        if data and isinstance(data.get("rooms"), list):
            self.rooms = data["rooms"]
            self.update_time(data)

    def refresh_bookings(self, force=False):
        now = time.monotonic()
        if not force and now - self.last_booking_refresh < BOOKING_REFRESH_SECONDS:
            return
        data = self.fetch_all_bookings()
        self.last_booking_refresh = now
        if data:
            self.raw_bookings = data
            try:
                with open("bookings_raw.json", "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=1)
            except OSError as exc:
                log.warning("Could not save bookings_raw.json: %s", exc)
        if data and isinstance(data.get("bookings"), list):
            self.bookings = {
                str(b.get("booking_id")): b
                for b in data["bookings"] if b.get("booking_id") is not None
            }
            for key, fields in self.overrides.items():
                self.bookings.setdefault(key, {}).update(fields)
            self.update_time(data)

    def fetch_all_bookings(self) -> Optional[dict]:
        first = self.api.get("/bookings")
        if not first or not isinstance(first.get("bookings"), list):
            return first
        rows, complete = list(first["bookings"]), True
        for page in range(2, int(first.get("pages") or 1) + 1):
            more = self.api.get("/bookings", {"page": page})
            if not more or more.get("page", page) != page or not isinstance(more.get("bookings"), list):
                log.warning("Could not read booking page %d; keeping earlier details", page)
                complete = False
                continue
            rows += more["bookings"]
        if not complete:    # do not forget bookings because one page failed
            have = {str(b.get("booking_id")) for b in rows}
            rows += [b for k, b in self.bookings.items() if k not in have]
        return {**first, "bookings": rows}

    def checkout_reminders(self):
        now = hotel_minutes(self.last_hotel_time)
        for key, b in self.bookings.items():
            due = hotel_minutes(b.get("checkout_due"))
            if (now is not None and due is not None and now >= due
                    and b.get("status") == "in_house" and key not in self.reminded):
                self.reminded.add(key)
                log.warning("CHECKOUT DUE: %s, room %s (staff to contact guest)",
                            b.get("guest", key), b.get("room"))

    def record(self, booking_id: Any, fields: dict):
        if booking_id is None:
            return
        fields = {**fields, "booking_id": booking_id}
        for extra in ("changes", "changed"):
            if isinstance(fields.get(extra), dict):
                fields.update(fields.pop(extra))
        self.overrides.setdefault(str(booking_id), {}).update(fields)
        self.bookings.setdefault(str(booking_id), {}).update(fields)

    def get_booking(self, booking_id: Any) -> Optional[dict]:
        key = str(booking_id)
        if key not in self.bookings:
            self.refresh_bookings(force=True)
        merged = {**(self.search_report(self.raw_bookings, key) or {}),
                  **self.bookings.get(key, {})}
        return merged or None

    def search_report(self, node: Any, key: str) -> Optional[dict]:
        if isinstance(node, dict):
            if key in (str(v) for v in node.values()) and len(node) > 1:
                return node
            node = list(node.values())
        if isinstance(node, list):
            for child in node:
                found = self.search_report(child, key)
                if found:
                    return found
        return None

    def blocked_rooms(self) -> set:
        """Rooms that must not be given to a guest."""
        return self.reserved | self.repairing | {i["room"] for i in self.repair_queue}

    def usable_rooms(self) -> list:
        blocked = self.blocked_rooms()
        return [r for r in self.rooms if room_number(r.get("room")) not in blocked]

    def guess_room(self, waited: int) -> Optional[str]:
        """Details unavailable: biggest room first, floor 1 first among equals.
        Smaller rooms are used only once the guest is close to leaving."""
        ready = [room_number(r.get("room")) for r in self.usable_rooms()
                 if r.get("clean") is True and not r.get("occupied_by")
                 and not r.get("cleaner_inside")]
        lowest = 2 if waited < 18 else 0
        ready = [n for n in ready if n and TYPE_RANK[room_type(n)] >= lowest]
        ready.sort(key=lambda n: (-TYPE_RANK[room_type(n)], room_floor(n), n))
        return ready[0] if ready else None

    def assign_arrival(self, booking_id: Any, data: Optional[dict] = None):
        if booking_id is None:
            log.warning("Arrival event has no booking_id: %s", data)
            return
        key = str(booking_id)
        if key in self.assigned:
            return
        entry = self.waiting.setdefault(
            key, {"id": booking_id, "info": dict(data or {}), "since": self.last_hotel_time})
        found = self.get_booking(booking_id)
        booking = {**entry["info"], **(found or {})}
        if not booking.get("room_type") and time.monotonic() - self.last_booking_refresh >= 3:
            self.refresh_bookings(force=True)
            booking.update(self.bookings.get(key, {}))
        guessing = not booking.get("room_type")
        waited = elapsed_hotel_minutes(entry["since"], self.last_hotel_time) or 0
        if guessing and waited < 8:
            log.warning("Arrival %s: booking details not in report yet", key)
            return

        self.refresh_rooms(force=True)
        # A room number on the booking does not prove the guest is in it.
        who = {key, str(booking.get("guest") or key)}
        if any(str(r.get("occupied_by")) in who for r in self.rooms):
            self.assigned.add(key)
            self.waiting.pop(key, None)
            return

        if guessing:
            room = self.guess_room(waited)
        else:
            room = choose_room(self.usable_rooms(), booking)
        log.info("Arrival %s details used: %s -> room %s", key, json.dumps(booking), room)
        if not room:
            log.warning("No ready room for arrival %s; its room type is now cleaned first", key)
            return

        if self.api.post("/assign", {"booking_id": booking_id, "room": room}) is None:
            log.warning("Assignment rejected for booking %s / room %s", key, room)
            return
        self.assigned.add(key)
        self.waiting.pop(key, None)
        self.record(booking_id, {"room": room})
        log.info("Assigned booking %s (%s) to room %s (%s, floor %s)",
                 key, booking.get("guest", "guest"), room, room_type(room), room_floor(room))
        self.refresh_rooms(force=True)

    def queue_cleaning(self, room: Any):
        room = room_number(room)
        if not room or room in self.cleaning:
            return
        if not any(item["room"] == room for item in self.clean_queue):
            self.clean_queue.append({"room": room, "queued_at": self.last_hotel_time})
        self.refresh_rooms(force=True)
        self.dispatch_cleaning()

    def needs(self, key: str, entry: dict) -> tuple:
        booking = {**entry["info"], **self.bookings.get(key, {})}
        rank = TYPE_RANK.get(str(booking.get("room_type") or "family").lower(), 0)
        step_free = bool(booking.get("step_free")) or parse_comment(
            str(booking.get("comment") or ""))["step_free"]
        return rank, step_free

    def difficulty(self, pair: tuple) -> tuple:
        rank, step_free = self.needs(*pair)
        waited = elapsed_hotel_minutes(pair[1]["since"], self.last_hotel_time) or 0
        return (not step_free, -rank, -waited)

    def clean_priority(self, item: dict) -> tuple:
        room = item["room"]
        # Highest priority: reserved rooms from the notice (must be clean by deadline)
        if room in self.reserved:
            # Check if deadline is approaching — urgent cleaning
            now = hotel_minutes(self.last_hotel_time)
            end = hotel_minutes(self.reserve_deadline)
            if now is not None and end is not None:
                # Time until deadline in hotel minutes
                time_left = (end - now) % (24 * 60)
                if time_left <= 30:
                    return (0, -time_left)  # most urgent first
            return (0, 0)
        # Serve the most urgent waiting guest this room can actually take.
        for place, (key, entry) in enumerate(sorted(self.waiting.items(), key=self.difficulty)):
            rank, step_free = self.needs(key, entry)
            spare = TYPE_RANK[room_type(room)] - rank
            if spare >= 0 and (not step_free or room_floor(room) == 1):
                return (1, place * 10 + spare)
        # Nobody waiting: keep floor 1 ready for step-free arrivals.
        return (2, 0 if room_floor(room) == 1 else 1)

    def dispatch_cleaning(self):
        self.refresh_rooms()

        # Queue every dirty empty room, not only rooms with a checkout event.
        queued = {i["room"] for i in self.clean_queue}
        for r in self.rooms:
            room = room_number(r.get("room"))
            if r.get("clean") is True and not r.get("cleaner_inside"):
                self.cleaning.discard(room)
            if (room and r.get("clean") is False and not r.get("occupied_by")
                    and not r.get("cleaner_inside")
                    and room not in queued and room not in self.cleaning):
                self.clean_queue.append({"room": room, "queued_at": self.last_hotel_time})

        by_room = {room_number(r.get("room")): r for r in self.rooms}
        # Sort: reserved rooms first, then by priority
        for item in sorted(self.clean_queue, key=self.clean_priority):
            if len(self.cleaning) >= 2:
                break
            room = item["room"]
            info = by_room.get(room)
            if info and (info.get("occupied_by") or info.get("cleaner_inside")):
                continue
            if info and info.get("clean") is not True:
                if self.api.post("/clean", {"room": room}) is None:
                    continue
                self.cleaning.add(room)
                log.info("Cleaner dispatched to room %s (%d/2 active) [priority=%s]",
                         room, len(self.cleaning), "reserved" if room in self.reserved else "normal")
            self.clean_queue.remove(item)

    def queue_repair(self, room: Any):
        room = room_number(room)
        if not room or room in self.repairing:
            return
        if any(item["room"] == room for item in self.repair_queue):
            return
        self.repair_queue.append({"room": room, "queued_at": self.last_hotel_time})
        self.dispatch_repairs()

    def dispatch_repairs(self):
        # Only attempt repair dispatch if the repair person is free.
        # If the API rejects with 409 (repair person busy), stop retrying
        # until a repair.finished event frees the person. Do not spam.
        if len(self.repairing) >= 1:
            return
        if not self.repair_queue:
            return
        if self.repair_blocked:
            # Repair person is busy — do not attempt until repair.finished.
            return
        item = self.repair_queue[0]
        room = item["room"]
        result = self.api.post("/repair", {"room": room})
        if result is None:
            # Repair person is busy — block retries until repair.finished.
            self.repair_blocked = True
            log.warning("Repair person busy; waiting for repair.finished before retrying")
            return
        self.repair_queue.popleft()
        self.repairing.add(room)
        log.info("Repair person dispatched to room %s", room)

    def handle_message(self, event_data: dict):
        message_id = event_data.get("message_id")
        if message_id is None or str(message_id) in self.replied:
            return
        message_id = str(message_id)
        booking_id = event_data.get("booking_id")
        message = str(event_data.get("text") or "")
        topics = detect_topics(message)
        escalate = needs_escalation(topics)

        if "room_problem" in topics:
            booking = self.get_booking(booking_id) or {}
            room = next((r.get("room") for r in self.rooms
                         if str(r.get("occupied_by")) == str(booking_id)),
                        booking.get("room"))
            if room:
                self.queue_repair(room)

        reply = make_reply(message, topics)
        result = self.api.post("/reply", {
            "message_id": event_data.get("message_id"),
            "text": ("I'm sorry you are waiting for your room. " + reply
                     if str(booking_id) in self.waiting else reply),
            "topics": topics,
            "escalate": escalate,
        })
        if result is not None:
            self.replied.add(message_id)
            self.pending_replies.pop(message_id, None)
            log.info("Replied to message %s; topics=%s; escalate=%s",
                     message_id, ",".join(topics), escalate)
        else:
            self.reply_tries[message_id] = self.reply_tries.get(message_id, 0) + 1
            if self.reply_tries[message_id] >= 4:    # do not hammer the old system
                self.pending_replies.pop(message_id, None)
                return
            self.pending_replies[message_id] = event_data
            log.error("Reply for message %s was not accepted; it will be retried", message_id)

    def handle_notice(self, event: dict):
        data = event.get("data") or {}
        notice_id = str(event.get("event_id", ""))
        if notice_id in self.notice_ids:
            return
        self.notice_ids.add(notice_id)
        notice = str(data.get("text") or data.get("message") or json.dumps(data))
        low = notice.lower()
        log.warning("MID-DAY NOTICE: %s", notice)
        log.warning("Notice deadline reported by API: %s", data.get("deadline", "not supplied"))

        # Refresh authoritative state before making incident decisions.
        self.refresh_rooms(force=True)
        self.refresh_bookings(force=True)

        # Extract explicit room numbers from the notice.
        mentioned_rooms = list(dict.fromkeys(re.findall(r"\b[1-4]0[1-5]\b", notice)))
        unusable = re.search(
                r"inspect|empty|vacat|vacant|clear|closed|out of (service|order|use)|"
                r"do not (use|assign)|cannot be used|can't be used|unusable|"
                r"move (the )?guest|paint|pest", low)
        if unusable:
            for floor in re.findall(r"\bfloor ([1-4])\b", low):
                mentioned_rooms += [f"{floor}0{n}" for n in range(1, 6)
                                    if f"{floor}0{n}" not in mentioned_rooms]
        if mentioned_rooms and unusable:
            self.reserved.update(mentioned_rooms)
            span = re.search(r"for (\d+|one|an|two|three) hours?", low)
            if span:
                count = {"one": 1, "an": 1, "two": 2, "three": 3}.get(span.group(1))
                self.hold_minutes = 60 * (count or int(span.group(1)))
            times = re.findall(r"\b\d{1,2}:\d{2}\b", notice)
            self.reserve_deadline = data.get("deadline") or (
                max(times, key=hotel_minutes) if times else None)
            log.warning("Holding rooms empty and cleaning them first: %s", mentioned_rooms)
            self.enforce_reserved()
            for room in mentioned_rooms:
                self.queue_cleaning(room)

        if any(k in low for k in ("leak", "broken", "repair", "maintenance",
                                  "fault", "not working", "damaged")):
            if mentioned_rooms:
                for room in mentioned_rooms:
                    self.queue_repair(room)
            else:
                # Do not dispatch repairs to arbitrary rooms. Use known guest-room
                # problem messages as the evidence for a repair target.
                log.warning("Notice mentions maintenance but no room is identifiable; checking queued jobs.")
                self.dispatch_repairs()

        if any(k in low for k in ("dirty", "cleaning", "housekeeping", "unclean")):
            if mentioned_rooms:
                for room in mentioned_rooms:
                    self.queue_cleaning(room)
            else:
                self.dispatch_cleaning()

        if any(k in low for k in ("guest", "message", "complaint", "safety",
                                  "refund", "manager", "urgent")):
            log.warning("Notice appears guest-related; pending guest messages are handled immediately on receipt.")

        if any(k in low for k in ("booking", "arrival", "check-in", "check in")):
            # Re-evaluate all known arrivals that have not yet received a room.
            for bid, booking in list(self.bookings.items()):
                if booking.get("status") in ("arriving", "arrived", "checked_in") and not booking.get("room"):
                    self.assign_arrival(bid)

        # Always verify after attempted actions and keep monitoring before deadline.
        self.refresh_rooms(force=True)
        self.refresh_bookings(force=True)
        log.warning("Notice response pass completed; queues: clean=%d repair=%d",
                    len(self.clean_queue), len(self.repair_queue))

    def enforce_reserved(self):
        now, end = hotel_minutes(self.last_hotel_time), hotel_minutes(self.reserve_deadline)
        if now is not None and end is not None and now > end + self.hold_minutes:
            self.reserved.clear()
            return
        for r in list(self.rooms):
            number = room_number(r.get("room"))
            guest = str(r.get("occupied_by"))
            if number not in self.reserved or not r.get("occupied_by"):
                continue
            booking = next((b for k, b in self.bookings.items()
                            if guest in (k, str(b.get("guest")))), None)
            if booking is None:
                booking = self.search_report(self.raw_bookings, guest) or (
                    {"booking_id": guest} if re.fullmatch(r"B\d+", guest) else None)
            if booking and booking.get("room_type"):
                # Only move to a room that is clean, free, not being repaired,
                # and not itself reserved.
                new = choose_room(self.usable_rooms(), booking)
            else:
                new = self.guess_room(99) if booking else None
            if new:
                # Double-check: never move a guest into a room needing repair
                # or a dirty room.
                room_info = next((rr for rr in self.rooms
                                  if room_number(rr.get("room")) == new), None)
                if room_info and (room_info.get("occupied_by")
                                  or room_info.get("cleaner_inside")
                                  or room_info.get("clean") is not True
                                  or new in self.repairing
                                  or new in self.reserved):
                    log.error("Cannot move guest from %s: no safe replacement room available", number)
                    continue
                if self.api.post(
                        "/assign", {"booking_id": booking["booking_id"], "room": new}) is not None:
                    log.warning("Moved guest from room %s to %s", number, new)
                    self.refresh_rooms(force=True)
            else:
                log.error("Room %s must be emptied and the guest could not be moved", number)

    def read_hold_file(self):
        """Rooms typed into hold.txt during the day are emptied, cleaned and held."""
        try:
            if os.path.getmtime("hold.txt") < self.started:
                return
            with open("hold.txt", encoding="utf-8-sig", errors="ignore") as fh:
                rooms = set(re.findall(r"\b[1-4]0[1-5]\b", fh.read()))
        except OSError:
            return
        if rooms - self.reserved:
            log.warning("Holding rooms from hold.txt: %s", sorted(rooms))
            self.reserved |= rooms

    def process_event(self, event: dict):
        event_id = event.get("event_id")
        if event_id is not None:
            event_key = str(event_id)
            if event_key in self.processed_events:
                return
            self.processed_events.add(event_key)

        try:
            with open("hotel_events.log", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(event) + "\n")
        except OSError as exc:
            log.warning("Could not write event log: %s", exc)

        self.update_time(event)
        etype = event.get("type", "")
        data = event.get("data") or {}

        if etype == "guest.arrived":
            self.assign_arrival(data.get("booking_id"), data)
        elif etype == "guest.checked_out":
            room = data.get("room")
            log.info("Checkout detected: room %s needs cleaning", room)
            self.queue_cleaning(room)
        elif etype == "message.received":
            self.handle_message(data)
        elif etype == "cleaning.finished":
            room = room_number(data.get("room"))
            if room:
                self.cleaning.discard(room)
                log.info("Cleaning completed in room %s; active cleaners=%d",
                         room, len(self.cleaning))
            self.refresh_rooms(force=True)
            self.dispatch_cleaning()
        elif etype == "repair.finished":
            room = room_number(data.get("room"))
            if room:
                self.repairing.discard(room)
                log.info("Repair completed in room %s; repair person available", room)
            self.repair_blocked = False
            self.dispatch_repairs()
        elif etype == "notice":
            self.handle_notice(event)
        elif etype == "booking.cancelled":
            log.info("Booking cancelled: %s", data.get("booking_id"))
            self.waiting.pop(str(data.get("booking_id")), None)
            self.record(data.get("booking_id"), {"status": "cancelled"})
            self.refresh_bookings(force=True)
        elif etype in ("booking.created", "booking.changed"):
            self.record(data.get("booking_id"), data)
            self.refresh_bookings(force=True)
            log.info("%s: %s", etype, data.get("booking_id", "booking update"))
        else:
            log.warning("UNHANDLED EVENT %s: %s", etype, data)

    def retry_unassigned_arrivals(self):
        self.refresh_rooms(force=True)
        for key, entry in sorted(self.waiting.items(), key=self.difficulty):
            if key not in self.waiting:
                continue
            waited = elapsed_hotel_minutes(entry["since"], self.last_hotel_time)
            if waited is not None and waited > 40:
                self.waiting.pop(key)    # the guest has left by now
                continue
            self.assign_arrival(entry["id"])
        if self.reserved:
            self.enforce_reserved()

    def run(self):
        log.info("HotelRunner V9 starting. Waiting for a running hotel day...")
        self.refresh_rooms(force=True)
        self.refresh_bookings(force=True)
        if self.rooms:
            log.info("Loaded %d rooms and %d bookings", len(self.rooms), len(self.bookings))

        last_status_check = 0.0
        last_events_check = 0.0
        last_retry = 0.0
        day_started = False

        while True:
            try:
                now = time.monotonic()

                # Status and event polling are kept below the API's 5 req/sec limit.
                if now - last_status_check >= 2.0:
                    status = self.api.get("/status")
                    last_status_check = now
                    if status is not None:
                        day_started = True
                        self.update_time(status)
                        if status.get("finished") is True:
                            log.info("Hotel day finished at %s", self.last_hotel_time)
                            break

                if day_started and now - last_events_check >= 1.0:
                    result = self.api.get("/events", {"after": self.last_event_id})
                    last_events_check = now
                    if result:
                        self.update_time(result)
                        events = result.get("events") or []
                        for event in events:
                            try:
                                self.process_event(event)
                            except Exception:
                                log.exception("Event failed, continuing: %s", event)
                        if result.get("next") is not None:
                            self.last_event_id = result["next"]
                        elif events:
                            self.last_event_id = events[-1].get("event_id", self.last_event_id)

                if day_started:
                    self.read_hold_file()
                    self.refresh_rooms()
                    self.refresh_bookings()
                    self.checkout_reminders()
                    self.dispatch_cleaning()
                    self.dispatch_repairs()
                    if now - last_retry >= 2.0:
                        self.retry_unassigned_arrivals()
                        for data in list(self.pending_replies.values()):
                            self.handle_message(data)
                        last_retry = now

                if not day_started:
                    # Keep the user informed: distinguish an inactive day from a
                    # connection/authentication failure (those are logged by HotelAPI).
                    if int(now) % 10 == 0:
                        log.warning(
                            "WAITING FOR HOTEL DAY: no successful /status response yet. "
                            "If the message above says HTTP 409, start the day in the browser. "
                            "If it reports 401/403, check the API key; if it reports a "
                            "network error, check internet/DNS/firewall."
                        )
                time.sleep(POLL_SECONDS)
            except Exception:
                log.exception("Cycle failed; continuing")
                time.sleep(POLL_SECONDS)

        log.info(
            "Final state: events=%d, cleaning_active=%d, cleaning_queued=%d, "
            "repair_active=%d, repair_queued=%d, replies=%d",
            len(self.processed_events), len(self.cleaning), len(self.clean_queue),
            len(self.repairing), len(self.repair_queue), len(self.replied)
        )


def main():
    key = os.getenv("HOTEL_API_KEY", "").strip()
    if not key:
        print("HOTEL_API_KEY is not set in this Command Prompt session.")
        print("You can paste the key below; input will be hidden.")
        key = getpass("Hotel API key: ").strip()

    if not key:
        print("ERROR: No API key supplied. Exiting.")
        sys.exit(2)

    api = HotelAPI(key)

    print("=" * 66)
    print("AZZURRO HOTEL RUNNER — CONNECTION DIAGNOSTIC BUILD")
    print("=" * 66)
    print("Checking the hotel API before starting the event loop...")

    # A 409 on /status can mean the day has not been started yet.
    # A 401/403 or network error is printed with its actual cause.
    status = api.get("/status")
    if status is not None:
        print("API connection: HTTP request succeeded.")
        print("Hotel status:", json.dumps(status, ensure_ascii=False))
    else:
        print("Preflight did not receive a successful status response.")
        print("The exact HTTP/network reason is printed above.")
        print("The runner will continue checking and will print the reason again periodically.")

    try:
        runner = HotelRunner(api)
        runner.run()
    except KeyboardInterrupt:
        log.warning("Stopped by user.")
    except Exception:
        log.exception("Unexpected fatal error.")
        sys.exit(1)


if __name__ == "__main__":
    main()
