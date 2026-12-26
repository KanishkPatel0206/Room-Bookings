# Conference Room Booking

A desktop app for booking conference rooms. People can register, see the rooms, book a time slot and cancel it. An administrator can add or remove rooms and see every booking.

![The room list](assets/rooms.png)

## Run it

```bash
git clone https://github.com/KanishkPatel0206/Room-Bookings.git
cd Room-Bookings
pip install pygame
python app.py
```

**Demo login:** user `admin`, password `admin`.

## How it works

The window (`app.py`) starts a second program, the backend, and sends it short text commands such as `RESERVE|A|101|2027-01-05|10|12|Team meeting`. The backend checks each request, so two bookings can't overlap in the same room.

| File | Purpose |
|---|---|
| `app.py` | The window, made with Pygame |
| `ced2_backend.py` | The backend used by the window |
| `ced2.cpp` | An earlier C++ version of the backend, which also saves its data to files |

## Known limits

- This is a learning project, not ready for real use: the admin password is public and passwords are only simply hashed.
- The Python backend keeps bookings in memory, so they are gone when you close the app.
- Bookings use whole hours.
