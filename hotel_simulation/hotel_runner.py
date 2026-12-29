#!/usr/bin/env python3
"""
AZZURRO HOTELS — Hotel Day Runner
=================================
Autonomously runs a simulated hotel for one day by polling the hotel API
and making decisions: room assignment, cleaning, repairs, guest messages,
and handling the mid-day notice.

Run:  python3 hotel_runner.py
The program polls the API every 1 second and takes action on each event.
"""

import json
import time
import sys
import re
import urllib.request
import urllib.error

BASE = "https://ai-interview.azzurrohotels.com/api/hotel/v1"
KEY = "hotel_QZK1NHSsPgEWjMA9CawmPOGM"

# ---------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------
def api_get(path, params=None):
    url = BASE + path
    if params:
        url += "?" + "&".join(f"{k}={v}" for k, v in params.items())
    req = urllib.request.Request(url, method="GET")
    req.add_header("Authorization", f"Bearer {KEY}")
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        # 409 = no day running yet; treat as "wait" not an error
        if e.code == 409:
            return None
        print(f"  [API ERROR GET {path}]: HTTP {e.code}")
        return None
    except Exception as e:
        print(f"  [API ERROR GET {path}]: {e}")
        return None


def api_post(path, body):
    url = BASE + path
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {KEY}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 409:
            return None
        print(f"  [API ERROR POST {path}]: HTTP {e.code}")
        return None
    except Exception as e:
        print(f"  [API ERROR POST {path}]: {e}")
        return None


# ---------------------------------------------------------------------
# Room type logic
# ---------------------------------------------------------------------
def room_type(room):
    """Return room type from room number: single, double, or family."""
    last = int(room[-1])
    if last in (1, 2):
        return "single"
    if last in (3, 4):
        return "double"
    if last == 5:
        return "family"
    return "single"


# Type hierarchy: guest can get a bigger room, never smaller
TYPE_RANK = {"single": 0, "double": 1, "family": 2}
TYPE_LABEL = {0: "single", 1: "double", 2: "family"}


def floor_of(room):
    """Return floor from room number (101-105=floor1, etc.)."""
    return int(room[0])


def room_size_rank(room):
    return TYPE_RANK[room_type(room)]


# ---------------------------------------------------------------------
# Comment parsing — extract room-suitability hints from booking comments
# ---------------------------------------------------------------------
COMMENT_KEYWORDS = {
    "step_free":   ["step free", "step-free", "accessible", "wheelchair", "disabled"],
    "family":      ["family", "children", "child", "kids", "2 adults", "2 adult"],
    "double":      ["double", "two people", "2 people", "two guests"],
    "single":      ["single", "one person", "1 person", "solo"],
    "quiet":       ["quiet"],
    "near_elevator": ["elevator", "lift", "near elevator"],
    "top_floor":   ["top floor", "upper floor", "high floor"],
    "ground_floor": ["ground floor", "floor 1", "first floor"],
}


def parse_comment(comment):
    """Return a dict of hints extracted from a booking comment."""
    hints = {}
    if not comment:
        return hints
    low = comment.lower()
    for hint, keywords in COMMENT_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            hints[hint] = True
    return hints


# ---------------------------------------------------------------------
# Message topic detection and reply generation
# ---------------------------------------------------------------------
TOPIC_KEYWORDS = {
    "room_problem":  ["broken", "broken", "leak", "leak", "mold", "damaged",
                      "fridge", "ac", "air conditioning", "toilet", "bathroom",
                      "bed", "light", "outage", "power", "smell", "stain",
                      "not working", "broken", "damage"],
    "noise":         ["noisy", "noise", "loud", "sound", "shouting", "party"],
    "late_arrival":  ["late", "arrive late", "arriving late", "delay", "delayed"],
    "early_checkin": ["early check", "early check-in", "early arrival",
                      "check in early", "arrive early"],
    "refund":        ["refund", "money back", "cancel", "chargeback", "complaint"],
    "lost_property": ["lost", "lost item", "missing", "left behind", "forgot"],
    "safety":        ["hurt", "injured", "emergency", "fire", "unsafe",
                      "dangerous", "medical", "hospital", "bleeding", "gas"],
    "question":      ["question", "what time", "where is", "how do", "can you",
                      "could you", "when does", "what is"],
}


def detect_topics(text):
    topics = []
    if not text:
        return topics
    low = text.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            topics.append(topic)
    return topics


def should_escalate(topics, text):
    """escalate=true when guest wants money back or someone could get hurt."""
    if "refund" in topics:
        return True
    if "safety" in topics:
        return True
    low = (text or "").lower()
    if any(kw in low for kw in ["refund", "money back", "hurt", "injured",
                                "emergency", "fire", "unsafe", "dangerous",
                                "medical", "hospital"]):
        return True
    return False


def generate_reply(text, topics, booking=None):
    """Generate a contextual reply to a guest message."""
    if "safety" in topics:
        return ("I'm sorry to hear this — this is being escalated immediately. "
                "Our team is treating this as a priority and will address it right away.")
    if "refund" in topics:
        return ("I understand your concern regarding this. I'm escalating this to "
                "management for review. Our manager will follow up with you shortly "
                "to discuss this properly.")
    if "room_problem" in topics:
        return ("I'm sorry about the issue in your room. I've sent our maintenance "
                "team to address it right away. We'll let you know as soon as it's resolved.")
    if "noise" in topics:
        return ("I'm sorry for the disturbance. I'm looking into this now and will "
                "take care of it as quickly as possible.")
    if "lost_property" in topics:
        return ("Thank you for letting us know. I've logged your report and our team "
                "will check on this and get back to you as soon as we find it.")
    if "late_arrival" in topics:
        return ("Thank you for the update. We've noted your later arrival and your "
                "room will be ready for you when you arrive.")
    if "early_checkin" in topics:
        return ("I'll check what's available for an early check-in and get back to "
                "you shortly. We'll do our best to accommodate.")
    if "question" in topics:
        return ("Thank you for your question. I'm happy to help — I've noted this "
                "and will get back to you with the information you need.")
    return ("Thank you for your message. I've received your note and am looking "
            "into it. I'll follow up with you shortly.")


# ---------------------------------------------------------------------
# Room selection
# ---------------------------------------------------------------------
def select_room(rooms, booking, hints):
    """
    Find the best suitable room for an arriving guest.
    Criteria:
      - Free (occupied_by is empty/None)
      - Clean
      - No cleaner inside
      - Room type >= booked type (guest can have bigger, not smaller)
      - step_free guests must be on floor 1
      - Follow comment hints (quiet, near elevator, etc.)
    Returns the best room number, or None.
    """
    booked_type = booking.get("room_type", "single")
    required_rank = TYPE_RANK.get(booked_type, 0)
    step_free = booking.get("step_free", False)
    children = booking.get("children", 0)

    candidates = []
    for room in rooms:
        occupied = room.get("occupied_by")
        clean = room.get("clean", False)
        cleaner_inside = room.get("cleaner_inside", False)

        # Must be free
        if occupied:
            continue
        # Must be clean
        if not clean:
            continue
        # No cleaner inside
        if cleaner_inside:
            continue
        # Room must be >= booked type
        if room_size_rank(room["room"]) < required_rank:
            continue
        # step_free guests must be on floor 1
        if step_free and floor_of(room["room"]) != 1:
            continue

        candidates.append(room)

    if not candidates:
        return None

    # Apply comment hints for ranking
    floor_pref = None
    if hints.get("ground_floor") or step_free:
        floor_pref = 1
    elif hints.get("top_floor"):
        floor_pref = 4
    elif hints.get("quiet"):
        floor_pref = 4  # upper floors tend to be quieter

    if hints.get("near_elevator"):
        floor_pref = floor_pref or 1  # floor 1 has elevator access

    # Prefer exact type match first, then closest type, then prefer preferred floor
    def score(room):
        s = 0
        room_t = room_type(room["room"])
        # Exact type match scores highest
        if room_t == booked_type:
            s += 100
        # Smaller gap is better (prefer not over-allocating)
        s += -abs(TYPE_RANK[room_t] - required_rank)
        # Floor preference
        if floor_pref and floor_of(room["room"]) == floor_pref:
            s += 50
        # Family with children -> prefer family room
        if children and room_t == "family":
            s += 20
        return s

    candidates.sort(key=score, reverse=True)
    return candidates[0]["room"]


# ---------------------------------------------------------------------
# Main state
# ---------------------------------------------------------------------
class HotelState:
    def __init__(self):
        self.rooms = []
        self.bookings = {}
        self.last_event_id = 0
        self.pending_messages = {}        # message_id -> {text, booking_id, received_at}
        self.clean_queue = []             # list of (room, queued_at_hotel_time)
        self.repair_queue = []            # list of (room, queued_at_hotel_time)
        self.cleaning_in_progress = set()
        self.repair_in_progress = set()
        self.cleaners_free = 2            # 2 cleaners total
        self.repair_free = 1              # 1 repair person
        self.notice_active = False
        self.notice_text = ""
        self.notice_deadline = None
        self.day_finished = False
        self.last_hotel_time = None
        self.event_log = []


def log(msg, state):
    ht = state.last_hotel_time or "?"
    print(f"[{ht}] {msg}", flush=True)


# ---------------------------------------------------------------------
# Event processing
# ---------------------------------------------------------------------
def fetch_rooms(state):
    data = api_get("/rooms")
    if data and "rooms" in data:
        state.rooms = data["rooms"]
        if "hotel_time" in data:
            state.last_hotel_time = data["hotel_time"]


def fetch_bookings(state):
    data = api_get("/bookings")
    if data and "bookings" in data:
        state.bookings = {}
        for b in data["bookings"]:
            state.bookings[b["booking_id"]] = b
        if "hotel_time" in data:
            state.last_hotel_time = data["hotel_time"]


def process_event(event, state):
    etype = event.get("type", "")
    data = event.get("data", {})
    state.event_log.append(event)

    if etype == "guest.arrived":
        booking_id = data.get("booking_id")
        handle_arrival(booking_id, state)

    elif etype == "guest.checked_out":
        room = data.get("room")
        handle_checkout(room, state)

    elif etype == "message.received":
        mid = data.get("message_id")
        booking_id = data.get("booking_id")
        text = data.get("text", "")
        handle_message(mid, booking_id, text, state)

    elif etype == "cleaning.finished":
        room = data.get("room")
        handle_cleaning_finished(room, state)

    elif etype == "repair.finished":
        room = data.get("room")
        handle_repair_finished(room, state)

    elif etype == "notice":
        handle_notice(data, state)

    elif etype in ("booking.created", "booking.changed", "booking.cancelled"):
        # Bookings are refreshed hourly via /bookings, but we log for reference
        if etype == "booking.cancelled":
            booking_id = data.get("booking_id")
            log(f"Booking cancelled: {booking_id}", state)


def handle_arrival(booking_id, state):
    booking = state.bookings.get(booking_id)
    if not booking:
        log(f"Arrival {booking_id} — no booking data, skipping", state)
        return

    # Check if already assigned a room
    if booking.get("room"):
        log(f"Arrival {booking_id} — already has room {booking['room']}", state)
        return

    hints = parse_comment(booking.get("comment", ""))
    room = select_room(state.rooms, booking, hints)

    if room:
        result = api_post("/assign", {"booking_id": booking_id, "room": room})
        log(f"Arrival {booking_id} ({booking.get('guest','?')}) -> assigned room {room}"
            f" [{room_type(room)}, floor {floor_of(room)}]", state)
    else:
        log(f"Arrival {booking_id} ({booking.get('guest','?')}) -> NO suitable room, "
            f"guest will wait 30min then leave", state)


def handle_checkout(room, state):
    log(f"Checkout: room {room} now dirty, queuing for cleaning", state)
    state.clean_queue.append((room, state.last_hotel_time))
    dispatch_cleaning(state)


def handle_message(mid, booking_id, text, state):
    if mid in state.pending_messages:
        return  # already replied
    state.pending_messages[mid] = {
        "text": text,
        "booking_id": booking_id,
        "received_at": state.last_hotel_time,
    }
    topics = detect_topics(text)
    escalate = should_escalate(topics, text)
    log(f"Message {mid} from booking {booking_id}: topics={topics}, escalate={escalate}", state)

    # If room_problem, dispatch repair for the guest's room
    if "room_problem" in topics:
        booking = state.bookings.get(booking_id, {})
        room = booking.get("room")
        if room and room not in state.repair_in_progress:
            state.repair_queue.append((room, state.last_hotel_time))
            log(f"  -> Room problem in room {room}, queuing repair", state)
            dispatch_repairs(state)

    reply = generate_reply(text, topics, booking_id)
    result = api_post("/reply", {
        "message_id": mid,
        "text": reply,
        "topics": topics,
        "escalate": escalate,
    })
    if result:
        log(f"  -> Replied to {mid}", state)
        del state.pending_messages[mid]


def handle_cleaning_finished(room, state):
    if room in state.cleaning_in_progress:
        state.cleaning_in_progress.discard(room)
    log(f"Cleaning finished: room {room} is now clean", state)
    # Room is now clean and available
    fetch_rooms(state)
    dispatch_cleaning(state)


def handle_repair_finished(room, state):
    if room in state.repair_in_progress:
        state.repair_in_progress.discard(room)
    log(f"Repair finished: room {room}", state)
    dispatch_repairs(state)


def handle_notice(data, state):
    text = data.get("text", "")
    state.notice_active = True
    state.notice_text = text
    state.notice_deadline = data.get("deadline")
    log(f"!!! NOTICE RECEIVED !!!", state)
    log(f"   Text: {text}", state)
    if state.notice_deadline:
        log(f"   Deadline: {state.notice_deadline}", state)
    log("   Responding to notice...", state)

    # Act on the notice based on content
    low = text.lower()
    if any(kw in low for kw in ["broken", "repair", "maintenance", "damage", "leak"]):
        # Dispatch repair for any room with known issues
        dispatch_repairs(state)
        log("   -> Notice involves repair/maintenance. Dispatched repair person.", state)
    if any(kw in low for kw in ["clean", "dirty", "housekeeping"]):
        dispatch_cleaning(state)
        log("   -> Notice involves cleaning. Dispatched cleaners.", state)
    if any(kw in low for kw in ["guest", "message", "complaint", "escalation"]):
        log("   -> Notice involves guest issues. Ensuring all messages are replied to.", state)
        reply_urgent_messages(state)
    if any(kw in low for kw in ["system", "api", "outage", "down"]):
        log("   -> Notice involves system issue. Continuing to monitor and operate.", state)
    if not any(kw in low for kw in ["broken", "repair", "maintenance", "damage", "leak",
                                     "clean", "dirty", "housekeeping", "guest", "message",
                                     "complaint", "escalation", "system", "api", "outage", "down"]):
        log("   -> Notice acknowledged. Continuing normal operations and monitoring.", state)

    state.notice_active = False


def reply_urgent_messages(state):
    """Reply to any pending messages, prioritizing safety/escalation."""
    for mid, info in list(state.pending_messages.items()):
        topics = detect_topics(info["text"])
        escalate = should_escalate(topics, info["text"])
        reply = generate_reply(info["text"], topics, info.get("booking_id"))
        api_post("/reply", {
            "message_id": mid,
            "text": reply,
            "topics": topics,
            "escalate": escalate,
        })
        log(f"   -> Replied to urgent message {mid} (escalate={escalate})", state)
        del state.pending_messages[mid]


# ---------------------------------------------------------------------
# Dispatch helpers
# ---------------------------------------------------------------------
def dispatch_cleaning(state):
    """Assign a cleaner to a dirty room if a cleaner is free."""
    while state.cleaners_free > 0 and state.clean_queue:
        room, _ = state.clean_queue.pop(0)
        # Double-check room is not occupied and not already being cleaned
        room_info = next((r for r in state.rooms if r["room"] == room), None)
        if room_info and not room_info.get("occupied_by") and not room_info.get("cleaner_inside"):
            result = api_post("/clean", {"room": room})
            if result is not None:
                state.cleaning_in_progress.add(room)
                state.cleaners_free -= 1
                log(f"Dispatched cleaner to room {room}", state)
        # If room is occupied or being cleaned, skip it
        else:
            log(f"Skipping cleaning of room {room} (occupied or busy)", state)


def dispatch_repairs(state):
    """Assign the repair person to a room needing repair."""
    while state.repair_free > 0 and state.repair_queue:
        room, _ = state.repair_queue.pop(0)
        if room not in state.repair_in_progress:
            result = api_post("/repair", {"room": room})
            if result is not None:
                state.repair_in_progress.add(room)
                state.repair_free -= 1
                log(f"Dispatched repair person to room {room}", state)


# ---------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------
def main():
    print("=" * 70)
    print("AZZURRO HOTELS — Hotel Day Runner")
    print("=" * 70)
    print("Polling the hotel API and running the hotel autonomously.")
    print("Press Ctrl+C to stop.\n")

    state = HotelState()

    # Initial fetch
    fetch_rooms(state)
    fetch_bookings(state)

    if state.rooms:
        print(f"Loaded {len(state.rooms)} rooms.")
        for r in state.rooms:
            print(f"  Room {r['room']} — floor {r.get('floor','?')}, "
                  f"{room_type(r['room'])}, occupied={r.get('occupied_by','')}, "
                  f"clean={r.get('clean')}, cleaner_inside={r.get('cleaner_inside')}")
        print()
    else:
        print("No rooms loaded — make sure a hotel day is running on the interview page.")
        print("Waiting for day to start...\n")

    poll_count = 0
    waiting_for_day = True
    try:
        while True:
            poll_count += 1

            # Check if day has finished
            status = api_get("/status")
            if status is None:
                # No day running yet — wait silently
                if waiting_for_day and poll_count % 10 == 0:
                    print(f"  Waiting for hotel day to start... (poll {poll_count})", flush=True)
                waiting_for_day = True
                time.sleep(2)
                continue

            waiting_for_day = False
            if "hotel_time" in status:
                state.last_hotel_time = status["hotel_time"]
            if status.get("finished", False):
                state.day_finished = True
                print(f"\n[{state.last_hotel_time}] Day has finished. Finalizing.")
                break

            # Refresh rooms and bookings periodically
            if poll_count % 5 == 0:
                fetch_rooms(state)
                fetch_bookings(state)

            # Fetch new events
            events_data = api_get("/events", {"after": state.last_event_id})
            if events_data and "events" in events_data:
                events = events_data["events"]
                if "hotel_time" in events_data:
                    state.last_hotel_time = events_data["hotel_time"]
                for ev in events:
                    eid = ev.get("event_id", 0)
                    if eid > state.last_event_id:
                        state.last_event_id = eid
                    process_event(ev, state)

            # Periodically dispatch cleaning and repairs
            if poll_count % 3 == 0:
                dispatch_cleaning(state)
                dispatch_repairs(state)

            # Reply to any pending messages (double-check)
            for mid in list(state.pending_messages.keys()):
                info = state.pending_messages[mid]
                topics = detect_topics(info["text"])
                escalate = should_escalate(topics, info["text"])
                reply = generate_reply(info["text"], topics, info.get("booking_id"))
                result = api_post("/reply", {
                    "message_id": mid,
                    "text": reply,
                    "topics": topics,
                    "escalate": escalate,
                })
                if result is not None:
                    del state.pending_messages[mid]
                    log(f"Replied to pending message {mid}", state)

            time.sleep(1)

    except KeyboardInterrupt:
        print(f"\n\nStopped by user at hotel time {state.last_hotel_time}.")
        print(f"Total events processed: {len(state.event_log)}")

    print("\nHotel day runner finished.")
    print(f"Events processed: {len(state.event_log)}")
    print(f"Cleaners free: {state.cleaners_free}")
    print(f"Repair person free: {state.repair_free == 1}")


if __name__ == "__main__":
    main()
