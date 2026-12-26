#!/usr/bin/env python3
"""
Conference Room Booking Backend (Python implementation)
Simulates the C++ ced2 backend for the Pygame GUI
"""

import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

# ─── Data Structures ────────────────────────────────────────────────────────────
rooms = [
    {"building": "A", "roomId": "101", "description": "Conference Room A-101", "capacity": 10},
    {"building": "A", "roomId": "102", "description": "Board Room", "capacity": 20},
    {"building": "B", "roomId": "201", "description": "Lab B-201", "capacity": 15},
]

bookings = []
users = {"admin": {"password_hash": "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918", "role": "admin"}}
current_user = None
current_role = None

def handle_command(line: str):
    """Parse and handle a command from the GUI."""
    line = line.strip()
    if not line:
        print("READY", flush=True)
        return
    
    parts = line.split("|", 1)
    command = parts[0].strip()
    args_str = parts[1].strip() if len(parts) > 1 else ""
    
    try:
        if command == "LOGIN":
            handle_login(args_str)
        elif command == "WHOAMI":
            handle_whoami()
        elif command == "REGISTER":
            handle_register(args_str)
        elif command == "ADD_ROOM":
            handle_add_room(args_str)
        elif command == "RESERVE":
            handle_reserve(args_str)
        elif command == "LOGOUT":
            handle_logout()
        elif command == "REMOVE_ROOM":
            handle_remove_room(args_str)
        elif command == "CANCEL":
            handle_cancel(args_str)
        elif command == "LIST_ROOMS":
            handle_list_rooms()
        elif command == "LIST_BOOKINGS":
            handle_list_bookings(args_str)
        elif command == "LIST_ALL_BOOKINGS":
            handle_list_all_bookings()
        elif command == "LIST_USERS":
            handle_list_users()
        elif command == "EXIT":
            print("BYE", flush=True)
            sys.exit(0)
        elif command == "GET_ROOMS":
            handle_get_rooms()
        elif command == "GET_BOOKINGS":
            handle_get_bookings(args_str)
        elif command == "ADD_BOOKING":
            handle_add_booking(args_str)
        elif command == "CANCEL_BOOKING":
            handle_cancel_booking(args_str)
        elif command == "GET_USERS":
            handle_get_users()
        else:
            print(json.dumps({"error": f"Unknown command: {command}"}), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)

def handle_login(args_str: str):
    """Handle login command. Format: username|password"""
    global current_user, current_role
    try:
        parts = args_str.split("|")
        if len(parts) < 2:
            print("ERROR:Invalid login format", flush=True)
            return
        
        username = parts[0].strip()
        password = parts[1].strip()
        
        if username in users and users[username].get("password_hash") == hash_password(password):
            current_user = username
            current_role = users[username]["role"]
            print(f"OK:{current_role}", flush=True)
        else:
            print("ERROR:Invalid credentials", flush=True)
    except Exception as e:
        print(f"ERROR:{str(e)}", flush=True)

def handle_whoami():
    """Return current user info."""
    if current_user:
        print(f"OK:{current_user}|{current_role}", flush=True)
    else:
        print("ERROR:Not logged in", flush=True)

def handle_register(args_str: str):
    """Handle register command."""
    try:
        parts = args_str.split("|")
        if len(parts) < 3:
            print("ERROR:Usage REGISTER|user|pass|email", flush=True)
            return
        
        username = parts[0].strip()
        password = parts[1].strip()
        email = parts[2].strip()
        
        if username in users:
            print("ERROR:Username already exists", flush=True)
        else:
            users[username] = {
                "password_hash": hash_password(password),
                "role": "user",
                "email": email
            }
            print("OK:Registration successful", flush=True)
    except Exception as e:
        print(f"ERROR:{str(e)}", flush=True)

def handle_reserve(args_str: str):
    """Handle reserve/booking command. Format: building|roomId|date|startTime|endTime|purpose"""
    try:
        if current_user is None:
            print("ERROR:Please login first", flush=True)
            return
        parts = args_str.split("|")
        if len(parts) < 6:
            print("ERROR:Usage RESERVE|building|roomId|date|start|end|purpose", flush=True)
            return
        
        building = parts[0].strip()
        room_id = parts[1].strip()
        date = parts[2].strip()
        start_time = int(parts[3].strip())
        end_time = int(parts[4].strip())
        purpose = parts[5].strip()
        
        if start_time < 0 or end_time > 24 or start_time >= end_time:
            print("ERROR:Invalid time range (use 0-24, start < end)", flush=True)
            return

        # Check if room exists
        room_found = any(r["building"] == building and r["roomId"] == room_id for r in rooms)
        if not room_found:
            print("ERROR:Room not found", flush=True)
            return
        
        # Check for conflicts
        conflict = any(
            b["building"] == building and b["roomId"] == room_id and b["date"] == date
            and not (b["endTime"] <= start_time or b["startTime"] >= end_time)
            for b in bookings
        )
        if conflict:
            print("ERROR:Time slot already booked", flush=True)
            return
        
        # Create booking
        booking = {
            "building": building,
            "roomId": room_id,
            "username": current_user,
            "startTime": start_time,
            "endTime": end_time,
            "date": date,
            "purpose": purpose
        }
        bookings.append(booking)
        print("OK:Booking confirmed", flush=True)
    except ValueError:
        print("ERROR:Invalid time format", flush=True)
    except Exception as e:
        print(f"ERROR:{str(e)}", flush=True)

def handle_add_room(args_str: str):
    """Handle add room command. Format: building|roomId|description|capacity"""
    try:
        if current_role != "admin":
            print("ERROR:Admin access required", flush=True)
            return
        
        parts = args_str.split("|")
        if len(parts) < 4:
            print("ERROR:Usage ADD_ROOM|building|roomId|description|capacity", flush=True)
            return
        
        building = parts[0].strip()
        room_id = parts[1].strip()
        description = parts[2].strip()
        capacity = int(parts[3].strip())
        
        # Check if room already exists
        if any(r["building"] == building and r["roomId"] == room_id for r in rooms):
            print("ERROR:Room already exists", flush=True)
            return
        
        room = {
            "building": building,
            "roomId": room_id,
            "description": description,
            "capacity": capacity
        }
        rooms.append(room)
        print("OK:Room added successfully", flush=True)
    except ValueError:
        print("ERROR:Invalid capacity format", flush=True)
    except Exception as e:
        print(f"ERROR:{str(e)}", flush=True)

def handle_get_rooms():
    """Return list of all rooms."""
    print(json.dumps({"rooms": rooms}), flush=True)

def handle_get_bookings(args_str: str):
    """Return bookings, optionally filtered by date."""
    try:
        if args_str:
            args = json.loads(args_str)
            target_date = args.get("date", "")
            filtered = [b for b in bookings if b.get("date") == target_date]
        else:
            filtered = bookings
        print(json.dumps({"bookings": filtered}), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)

def handle_add_booking(args_str: str):
    """Add a new booking."""
    try:
        args = json.loads(args_str)
        booking = {
            "building": args.get("building"),
            "roomId": args.get("roomId"),
            "username": current_user,
            "startTime": args.get("startTime"),
            "endTime": args.get("endTime"),
            "date": args.get("date"),
            "purpose": args.get("purpose"),
        }
        bookings.append(booking)
        print(json.dumps({"ok": True, "bookingId": len(bookings) - 1}), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)

def handle_cancel_booking(args_str: str):
    """Cancel a booking."""
    try:
        args = json.loads(args_str)
        booking_id = args.get("bookingId")
        if 0 <= booking_id < len(bookings):
            bookings.pop(booking_id)
            print(json.dumps({"ok": True}), flush=True)
        else:
            print(json.dumps({"error": "Booking not found"}), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)

def handle_get_users():
    """Return user list (admin only)."""
    if current_role == "admin":
        print(json.dumps({"users": list(users.keys())}), flush=True)
    else:
        print(json.dumps({"error": "Admin access required"}), flush=True)

def handle_logout():
    """Forget the current user."""
    global current_user, current_role
    current_user = current_role = None
    print("OK:Logged out", flush=True)

def handle_remove_room(args_str: str):
    """Remove a room (admin only). Format: building|roomId"""
    if current_role != "admin":
        print("ERROR:Admin access required", flush=True)
        return
    building, _, room_id = (p.strip() for p in args_str.partition("|"))
    for r in rooms:
        if r["building"] == building and r["roomId"] == room_id:
            rooms.remove(r)
            print("OK:Room removed", flush=True)
            return
    print("ERROR:Room not found", flush=True)

def handle_cancel(args_str: str):
    """Cancel your own booking, or any booking as admin. Format: building|roomId|date|startTime"""
    if current_user is None:
        print("ERROR:Please login first", flush=True)
        return
    parts = [p.strip() for p in args_str.split("|")]
    if len(parts) < 4 or not parts[3].isdigit():
        print("ERROR:Usage CANCEL|building|roomId|date|startTime", flush=True)
        return
    for b in bookings:
        if ([b["building"], b["roomId"], b["date"], b["startTime"]] == parts[:3] + [int(parts[3])]
                and (current_role == "admin" or b["username"] == current_user)):
            bookings.remove(b)
            print("OK:Booking cancelled", flush=True)
            return
    print("ERROR:Booking not found or not authorized", flush=True)

def print_booking(b):
    print("BOOKING:" + "|".join(str(b[k]) for k in
          ("building", "roomId", "username", "date", "startTime", "endTime", "purpose")), flush=True)

def handle_list_rooms():
    for r in rooms:
        print(f"ROOM:{r['building']}|{r['roomId']}|{r['description']}|{r['capacity']}", flush=True)
    if not rooms:
        print("INFO:No rooms available", flush=True)

def handle_list_bookings(date: str):
    """The current user's bookings (all of them for admin), optionally for one date."""
    found = [b for b in bookings if (not date or b["date"] == date)
             and (current_role == "admin" or b["username"] == current_user)]
    for b in found:
        print_booking(b)
    if not found:
        print("INFO:No bookings found", flush=True)

def handle_list_all_bookings():
    if current_role != "admin":
        print("ERROR:Admin access required", flush=True)
        return
    for b in bookings:
        print_booking(b)
    if not bookings:
        print("INFO:No bookings", flush=True)

def handle_list_users():
    if current_role != "admin":
        print("ERROR:Admin access required", flush=True)
        return
    for name, u in users.items():
        print(f"USER:{name}|{u['role']}|{u.get('email', '')}", flush=True)

def hash_password(password: str) -> str:
    """Simple hash for demo purposes."""
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()

# ─── Main Loop ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        for line in sys.stdin:
            handle_command(line)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(json.dumps({"error": f"Backend error: {str(e)}"}), flush=True)
