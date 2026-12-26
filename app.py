"""
IIT Tirupati – Conference Room Booking System
Pygame window with a separate backend process (ced2_backend.py)
"""

import pygame
import subprocess
import threading
import os
import sys
import math
import time
from datetime import datetime, timedelta

# ── Launch backend ──────────────────────────────────────────────────────────────
# Uses the Python backend. ced2.cpp is a C++ version with the same commands.
import sys as sys_module
python_exe = sys_module.executable
BACKEND = [python_exe, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ced2_backend.py")]
proc = subprocess.Popen(
    BACKEND,
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, bufsize=1
)

output_lock = threading.Lock()
output_lines = []

def reader_thread():
    for line in proc.stdout:
        line = line.rstrip("\n")
        if line:
            with output_lock:
                output_lines.append(line)

threading.Thread(target=reader_thread, daemon=True).start()

def send(cmd: str):
    proc.stdin.write(cmd + "\n")
    proc.stdin.flush()

def drain(timeout=0.25):
    """Collect all output lines arriving within `timeout` seconds."""
    time.sleep(timeout)
    with output_lock:
        lines = list(output_lines)
        output_lines.clear()
    return lines

send("")  # wake

# ── Pygame init ─────────────────────────────────────────────────────────────────
pygame.init()
pygame.display.set_caption("IIT Tirupati – Conference Booking")
W, H = 1100, 720
screen = pygame.display.set_mode((W, H))
clock  = pygame.time.Clock()

# ── Fonts ───────────────────────────────────────────────────────────────────────
def load_font(size, bold=False):
    return pygame.font.SysFont("dejavusans", size, bold=bold)

F_TITLE  = load_font(34, True)
F_HEAD   = load_font(22, True)
F_BODY   = load_font(18)
F_SMALL  = load_font(14)
F_TINY   = load_font(12)

# ── Colour palette ───────────────────────────────────────────────────────────────
BG       = (10,  18,  35)
PANEL    = (18,  30,  54)
CARD     = (24,  40,  72)
ACCENT   = (0,  160, 230)
ACCENT2  = (255,180,  40)
SUCCESS  = (40, 200, 120)
ERROR    = (230,  60,  60)
MUTED    = (100, 130, 170)
WHITE    = (230, 245, 255)
BORDER   = (40,  70, 120)
HOVER    = (30,  55,  95)

# ── Utility draw helpers ─────────────────────────────────────────────────────────
def draw_rect_aa(surf, color, rect, radius=8, alpha=255):
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alpha), (0, 0, rect[2], rect[3]), border_radius=radius)
    surf.blit(s, (rect[0], rect[1]))

def draw_border(surf, color, rect, radius=8, width=1):
    pygame.draw.rect(surf, color, rect, width, border_radius=radius)

def text(surf, txt, font, color, x, y, center=False, right=False):
    s = font.render(str(txt), True, color)
    if center: x -= s.get_width() // 2
    if right:  x -= s.get_width()
    surf.blit(s, (x, y))
    return s.get_width()

def clamp_text(font, txt, max_w):
    full = str(txt)
    while font.size(txt)[0] > max_w and len(txt) > 3:
        txt = txt[:-1]
    if txt == full:
        return txt
    return txt + "…" if font.size(txt+"…")[0] <= max_w else txt

# ── Stars background ─────────────────────────────────────────────────────────────
import random
random.seed(42)
STARS = [(random.randint(0,W), random.randint(0,H), random.random()) for _ in range(160)]

def draw_bg(t):
    screen.fill(BG)
    for sx, sy, br in STARS:
        alpha = int(80 + 60 * math.sin(t * 0.8 + sx))
        c = int(alpha * br)
        pygame.draw.circle(screen, (c, c, c+30), (sx, sy), 1)

# ── Top bar ──────────────────────────────────────────────────────────────────────
def draw_topbar(logged_user, logged_role):
    draw_rect_aa(screen, PANEL, (0, 0, W, 58), radius=0)
    pygame.draw.line(screen, ACCENT, (0, 58), (W, 58), 1)
    # Logo circle
    pygame.draw.circle(screen, ACCENT, (36, 29), 18)
    pygame.draw.circle(screen, BG,     (36, 29), 14)
    text(screen, "IIT", F_TINY, ACCENT, 36, 29, center=True)
    text(screen, "IIT Tirupati – Conference Room Booking", F_HEAD, WHITE, 64, 16)
    if logged_user:
        role_col = ACCENT2 if logged_role == "admin" else SUCCESS
        text(screen, f"● {logged_user}  [{logged_role}]", F_SMALL, role_col, W-20, 22, right=True)
    else:
        text(screen, "Not logged in", F_SMALL, MUTED, W-20, 22, right=True)
    now = datetime.now().strftime("%a %d %b %Y  %H:%M")
    text(screen, now, F_SMALL, MUTED, W-20, 38, right=True)

# ── Input field class ─────────────────────────────────────────────────────────────
class InputField:
    def __init__(self, x, y, w, h=38, placeholder="", secret=False, label=""):
        self.rect = pygame.Rect(x, y, w, h)
        self.placeholder = placeholder
        self.secret = secret
        self.label = label
        self.text = ""
        self.active = False
        self.cursor_vis = True
        self.cursor_t = 0

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key not in (pygame.K_RETURN, pygame.K_TAB):
                self.text += event.unicode

    def draw(self, surf, dt):
        self.cursor_t += dt
        if self.cursor_t > 0.5:
            self.cursor_vis = not self.cursor_vis
            self.cursor_t = 0

        if self.label:
            text(surf, self.label, F_SMALL, MUTED, self.rect.x, self.rect.y - 18)

        border = ACCENT if self.active else BORDER
        draw_rect_aa(surf, CARD, self.rect, radius=6)
        draw_border(surf, border, self.rect, radius=6)

        display = ("●" * len(self.text)) if self.secret else self.text
        if display:
            t_surf = F_BODY.render(clamp_text(F_BODY, display, self.rect.w - 16), True, WHITE)
            surf.blit(t_surf, (self.rect.x+10, self.rect.y+9))
        else:
            t_surf = F_BODY.render(self.placeholder, True, MUTED)
            surf.blit(t_surf, (self.rect.x+10, self.rect.y+9))

        if self.active and self.cursor_vis and display:
            cx = self.rect.x + 10 + min(F_BODY.size(display)[0], self.rect.w-20)
            pygame.draw.line(surf, WHITE, (cx, self.rect.y+8), (cx, self.rect.y+28), 2)

# ── Button class ──────────────────────────────────────────────────────────────────
class Button:
    def __init__(self, x, y, w, h, label, color=None, text_color=WHITE, radius=8):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.color = color or ACCENT
        self.text_color = text_color
        self.radius = radius
        self.hovered = False
        self.clicked_at = 0

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.clicked_at = time.time()
                return True
        return False

    def draw(self, surf):
        self.hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        flash = max(0, 1 - (time.time() - self.clicked_at) * 6)
        r, g, b = self.color
        shade = 40 if self.hovered else 0
        col = (min(255, r+shade+int(flash*60)),
               min(255, g+shade+int(flash*60)),
               min(255, b+shade+int(flash*60)))
        draw_rect_aa(surf, col, self.rect, radius=self.radius)
        text(surf, self.label, F_BODY, self.text_color,
             self.rect.centerx, self.rect.centery - 9, center=True)

# ── Notification banner ────────────────────────────────────────────────────────────
class Notif:
    def __init__(self):
        self.msg   = ""
        self.color = SUCCESS
        self.until = 0

    def show(self, msg, ok=True):
        self.msg   = msg
        self.color = SUCCESS if ok else ERROR
        self.until = time.time() + 3.5

    def draw(self, surf):
        if time.time() > self.until: return
        alpha = min(255, int(255 * (self.until - time.time()) / 0.6))
        alpha = min(alpha, 220)
        draw_rect_aa(surf, self.color, (W//2-300, H-70, 600, 44), radius=10, alpha=alpha)
        text(surf, self.msg, F_BODY, WHITE, W//2, H-52, center=True)

notif = Notif()

# ── Table renderer ─────────────────────────────────────────────────────────────────
def draw_table(surf, rows, cols, x, y, col_widths, row_h=32):
    """rows: list of dicts or lists; cols: list of keys; col_widths: list of ints"""
    # Header
    hx = x
    draw_rect_aa(surf, ACCENT, (x-4, y, sum(col_widths)+8, row_h), radius=6)
    for i, col in enumerate(cols):
        text(surf, col, F_SMALL, BG, hx+8, y+8)
        hx += col_widths[i]
    y += row_h + 2
    for ri, row in enumerate(rows):
        bg = CARD if ri % 2 == 0 else PANEL
        draw_rect_aa(surf, bg, (x-4, y, sum(col_widths)+8, row_h), radius=4)
        rx = x
        vals = row if isinstance(row, (list,tuple)) else [row.get(c,"") for c in cols]
        for i, val in enumerate(vals):
            clipped = clamp_text(F_TINY, str(val), col_widths[i]-12)
            text(surf, clipped, F_TINY, WHITE, rx+8, y+9)
            rx += col_widths[i]
        y += row_h
    return y

# ── App state ─────────────────────────────────────────────────────────────────────
class App:
    SCREENS = ["login", "register", "dashboard", "rooms", "book", "my_bookings",
               "all_bookings", "manage_rooms", "manage_users"]

    def __init__(self):
        self.screen_name = "login"
        self.logged_user = ""
        self.logged_role = ""

        # Login screen
        self.inp_user  = InputField(W//2-160, 280, 320, label="Username")
        self.inp_pass  = InputField(W//2-160, 355, 320, secret=True, label="Password")
        self.btn_login = Button(W//2-80,  415, 160, 42, "Login", ACCENT)
        self.btn_goto_reg = Button(W//2-80, 468, 160, 36, "Register", PANEL, ACCENT)

        # Register screen
        self.reg_user  = InputField(W//2-160, 250, 320, label="Username")
        self.reg_pass  = InputField(W//2-160, 325, 320, secret=True, label="Password")
        self.reg_email = InputField(W//2-160, 400, 320, label="Email")
        self.btn_reg   = Button(W//2-80,  460, 160, 42, "Create Account", SUCCESS)
        self.btn_back  = Button(W//2-80,  512, 160, 36, "← Back", PANEL, ACCENT)

        # Dashboard nav buttons (admin)
        self.dash_btns_admin = [
            Button(60,  160, 220, 90, "📋  My Bookings",  CARD),
            Button(310, 160, 220, 90, "🏢  All Rooms",    CARD),
            Button(560, 160, 220, 90, "📅  Book a Room",  CARD),
            Button(810, 160, 220, 90, "🗂  All Bookings", CARD),
            Button(60,  270, 220, 90, "➕  Manage Rooms", CARD),
            Button(310, 270, 220, 90, "👥  Manage Users", CARD),
        ]
        self.dash_targets_admin = ["my_bookings","rooms","book","all_bookings",
                                   "manage_rooms","manage_users"]
        self.dash_btns_user = [
            Button(200, 200, 220, 90, "🏢  View Rooms",   CARD),
            Button(460, 200, 220, 90, "📅  Book a Room",  CARD),
            Button(720, 200, 220, 90, "📋  My Bookings",  CARD),
        ]
        self.dash_targets_user = ["rooms","book","my_bookings"]
        self.btn_logout = Button(W-140, H-60, 120, 38, "Logout", ERROR, WHITE, 8)

        # Rooms screen
        self.rooms_data = []

        # Booking screen
        self.book_bld  = InputField(80, 160, 200, label="Building")
        self.book_rid  = InputField(310, 160, 140, label="Room ID")
        self.book_date = InputField(480, 160, 180, placeholder="YYYY-MM-DD", label="Date")
        self.book_st   = InputField(690, 160, 100, placeholder="0-23", label="Start hr")
        self.book_et   = InputField(820, 160, 100, placeholder="1-24", label="End hr")
        self.book_purp = InputField(80, 250, 520, placeholder="Purpose / topic", label="Purpose")
        self.btn_book  = Button(620, 250, 180, 42, "Confirm Booking", SUCCESS)

        # My bookings
        self.my_bookings = []
        self.filter_date_inp = InputField(200, 120, 200, placeholder="YYYY-MM-DD (blank=all)", label="Filter by date")
        self.btn_filter = Button(420, 120, 100, 38, "Filter", ACCENT)
        self.cancel_bld = InputField(80, H-140, 160, placeholder="Building", label="Cancel: Building")
        self.cancel_rid = InputField(260, H-140, 120, placeholder="Room ID", label="Room ID")
        self.cancel_dt  = InputField(400, H-140, 160, placeholder="YYYY-MM-DD", label="Date")
        self.cancel_st  = InputField(580, H-140, 100, placeholder="Start hr", label="Start hr")
        self.btn_cancel = Button(700, H-140, 140, 38, "Cancel Booking", ERROR)

        # All bookings (admin)
        self.all_bookings = []

        # Manage rooms
        self.mr_bld  = InputField(80, 160, 180, label="Building")
        self.mr_rid  = InputField(280, 160, 120, label="Room ID")
        self.mr_desc = InputField(420, 160, 280, placeholder="Description", label="Description")
        self.mr_cap  = InputField(720, 160, 100, placeholder="Capacity", label="Capacity")
        self.btn_add_room = Button(840, 160, 140, 38, "Add Room", SUCCESS)
        self.rem_bld = InputField(80, 230, 180, label="Remove: Building")
        self.rem_rid = InputField(280, 230, 120, label="Room ID")
        self.btn_rem_room = Button(420, 230, 140, 38, "Remove", ERROR)

        # Manage users (admin)
        self.users_data = []

        self.t = 0.0

    # ── helpers ──────────────────────────────────────────────────────────────────
    def set_screen(self, name):
        self.screen_name = name
        if name == "rooms":       self.refresh_rooms()
        if name == "my_bookings": self.refresh_my_bookings()
        if name == "all_bookings":self.refresh_all_bookings()
        if name == "manage_users":self.refresh_users()

    def refresh_rooms(self):
        send("LIST_ROOMS")
        lines = drain()
        self.rooms_data = []
        for l in lines:
            if l.startswith("ROOM:"):
                parts = l[5:].split("|")
                if len(parts) >= 4:
                    self.rooms_data.append({
                        "Building":parts[0],"Room":parts[1],
                        "Description":parts[2],"Capacity":parts[3]
                    })

    def refresh_my_bookings(self, date=""):
        cmd = f"LIST_BOOKINGS|{date}" if date else "LIST_BOOKINGS"
        send(cmd)
        lines = drain()
        self.my_bookings = []
        for l in lines:
            if l.startswith("BOOKING:"):
                p = l[8:].split("|")
                if len(p) >= 7:
                    self.my_bookings.append({
                        "Building":p[0],"Room":p[1],"User":p[2],
                        "Date":p[3],"Start":p[4],"End":p[5],"Purpose":p[6]
                    })

    def refresh_all_bookings(self):
        send("LIST_ALL_BOOKINGS")
        lines = drain()
        self.all_bookings = []
        for l in lines:
            if l.startswith("BOOKING:"):
                p = l[8:].split("|")
                if len(p) >= 7:
                    self.all_bookings.append({
                        "Building":p[0],"Room":p[1],"User":p[2],
                        "Date":p[3],"Start":p[4],"End":p[5],"Purpose":p[6]
                    })

    def refresh_users(self):
        send("LIST_USERS")
        lines = drain()
        self.users_data = []
        for l in lines:
            if l.startswith("USER:"):
                p = l[5:].split("|")
                if len(p) >= 3:
                    self.users_data.append({"Username":p[0],"Role":p[1],"Email":p[2]})

    def back_btn(self):
        return Button(20, 68, 100, 32, "← Back", PANEL, ACCENT, 6)

    # ── screens ──────────────────────────────────────────────────────────────────
    def draw_login(self, dt):
        # Card
        cx, cy = W//2, H//2 - 30
        draw_rect_aa(screen, PANEL, (cx-220, 200, 440, 340), radius=14)
        draw_border(screen, BORDER, (cx-220, 200, 440, 340), radius=14)
        # IIT badge
        pygame.draw.circle(screen, ACCENT, (cx, 230), 22)
        text(screen, "IIT", F_SMALL, BG, cx, 230, center=True)
        text(screen, "IIT Tirupati", F_HEAD, WHITE, cx, 256, center=True)
        text(screen, "Conference Booking Portal", F_SMALL, MUTED, cx, 278, center=True)
        self.inp_user.draw(screen, dt)
        self.inp_pass.draw(screen, dt)
        self.btn_login.draw(screen)
        self.btn_goto_reg.draw(screen)
        # Demo credentials hint
        text(screen, "Demo: admin / admin", F_TINY, MUTED, cx, 510, center=True)

    def draw_register(self, dt):
        cx = W//2
        draw_rect_aa(screen, PANEL, (cx-220, 190, 440, 370), radius=14)
        draw_border(screen, BORDER, (cx-220, 190, 440, 370), radius=14)
        text(screen, "Create Account", F_HEAD, WHITE, cx, 210, center=True)
        text(screen, "IIT Tirupati Student / Staff", F_SMALL, MUTED, cx, 234, center=True)
        self.reg_user.draw(screen, dt)
        self.reg_pass.draw(screen, dt)
        self.reg_email.draw(screen, dt)
        self.btn_reg.draw(screen)
        self.btn_back.draw(screen)

    def draw_dashboard(self):
        text(screen, f"Welcome back, {self.logged_user}!", F_HEAD, WHITE, W//2, 110, center=True)
        text(screen, "What would you like to do today?", F_BODY, MUTED, W//2, 138, center=True)
        btns = self.dash_btns_admin if self.logged_role=="admin" else self.dash_btns_user
        for b in btns: b.draw(screen)
        self.btn_logout.draw(screen)

    def draw_rooms(self):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "Available Rooms", F_HEAD, WHITE, W//2, 80, center=True)
        if not self.rooms_data:
            text(screen, "No rooms found.", F_BODY, MUTED, W//2, 200, center=True)
        else:
            cols  = ["Building","Room","Description","Capacity"]
            widths= [180, 100, 520, 100]
            draw_table(screen, self.rooms_data, cols, 60, 120, widths)
        return bb

    def draw_book(self, dt):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "Book a Room", F_HEAD, WHITE, W//2, 80, center=True)
        text(screen, "Fill in the details below. Times are in 24-hour format.", F_SMALL, MUTED, W//2, 108, center=True)
        for f in [self.book_bld, self.book_rid, self.book_date,
                  self.book_st, self.book_et, self.book_purp]:
            f.draw(screen, dt)
        self.btn_book.draw(screen)
        return bb

    def draw_my_bookings(self, dt):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "My Bookings", F_HEAD, WHITE, W//2, 80, center=True)
        self.filter_date_inp.draw(screen, dt)
        self.btn_filter.draw(screen)
        if not self.my_bookings:
            text(screen, "No bookings found.", F_BODY, MUTED, W//2, 260, center=True)
        else:
            cols   = ["Building","Room","User","Date","Start","End","Purpose"]
            widths = [120, 80, 100, 110, 60, 60, 430]
            draw_table(screen, self.my_bookings, cols, 40, 175, widths)
        # Cancel bar
        draw_rect_aa(screen, CARD, (60, H-170, W-120, 120), radius=10)
        text(screen, "Cancel a booking:", F_SMALL, MUTED, 80, H-168)
        for f in [self.cancel_bld, self.cancel_rid, self.cancel_dt, self.cancel_st]:
            f.draw(screen, dt)
        self.btn_cancel.draw(screen)
        return bb

    def draw_all_bookings(self):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "All Bookings (Admin)", F_HEAD, WHITE, W//2, 80, center=True)
        if not self.all_bookings:
            text(screen, "No bookings.", F_BODY, MUTED, W//2, 220, center=True)
        else:
            cols   = ["Building","Room","User","Date","Start","End","Purpose"]
            widths = [120, 80, 110, 110, 60, 60, 420]
            draw_table(screen, self.all_bookings, cols, 40, 120, widths)
        return bb

    def draw_manage_rooms(self, dt):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "Manage Rooms (Admin)", F_HEAD, WHITE, W//2, 80, center=True)
        for f in [self.mr_bld, self.mr_rid, self.mr_desc, self.mr_cap]:
            f.draw(screen, dt)
        self.btn_add_room.draw(screen)
        for f in [self.rem_bld, self.rem_rid]:
            f.draw(screen, dt)
        self.btn_rem_room.draw(screen)
        # Show rooms below
        if self.rooms_data:
            text(screen, "Current rooms:", F_SMALL, MUTED, 60, 290)
            cols  = ["Building","Room","Description","Capacity"]
            widths= [180, 100, 520, 100]
            draw_table(screen, self.rooms_data, cols, 60, 315, widths)
        return bb

    def draw_manage_users(self):
        bb = self.back_btn(); bb.draw(screen)
        text(screen, "Manage Users (Admin)", F_HEAD, WHITE, W//2, 80, center=True)
        if not self.users_data:
            text(screen, "No users.", F_BODY, MUTED, W//2, 220, center=True)
        else:
            cols   = ["Username","Role","Email"]
            widths = [200, 120, 640]
            draw_table(screen, self.users_data, cols, 100, 130, widths)
        return bb

    # ── main loop ─────────────────────────────────────────────────────────────────
    def run(self):
        drain()  # discard READY line
        all_inputs = [
            self.inp_user, self.inp_pass,
            self.reg_user, self.reg_pass, self.reg_email,
            self.book_bld, self.book_rid, self.book_date,
            self.book_st, self.book_et, self.book_purp,
            self.filter_date_inp,
            self.cancel_bld, self.cancel_rid, self.cancel_dt, self.cancel_st,
            self.mr_bld, self.mr_rid, self.mr_desc, self.mr_cap,
            self.rem_bld, self.rem_rid,
        ]

        running = True
        while running:
            dt = clock.tick(60) / 1000.0
            self.t += dt
            draw_bg(self.t)
            draw_topbar(self.logged_user, self.logged_role)

            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    running = False

                for inp in all_inputs:
                    inp.handle(event)

                sn = self.screen_name

                # ── Login ──
                if sn == "login":
                    if self.btn_login.handle(event):
                        send(f"LOGIN|{self.inp_user.text}|{self.inp_pass.text}")
                        lines = drain()
                        ok = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        if ok:
                            self.logged_user = self.inp_user.text
                            # determine role
                            self.logged_role = "admin" if "admin" in msg else "user"
                            # ask backend to confirm role
                            send("WHOAMI")
                            wlines = drain()
                            for wl in wlines:
                                if "admin" in wl: self.logged_role = "admin"
                                elif "user"  in wl: self.logged_role = "user"
                            notif.show(f"Welcome, {self.logged_user}!")
                            self.set_screen("dashboard")
                            self.inp_user.text = ""
                            self.inp_pass.text = ""
                        else:
                            notif.show(msg.replace("ERROR:",""), ok=False)
                    if self.btn_goto_reg.handle(event):
                        self.set_screen("register")

                # ── Register ──
                elif sn == "register":
                    if self.btn_reg.handle(event):
                        send(f"REGISTER|{self.reg_user.text}|{self.reg_pass.text}|{self.reg_email.text}")
                        lines = drain()
                        ok = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        notif.show(msg.replace("OK:","").replace("ERROR:",""), ok=ok)
                        if ok:
                            self.set_screen("login")
                    if self.btn_back.handle(event):
                        self.set_screen("login")

                # ── Dashboard ──
                elif sn == "dashboard":
                    if self.btn_logout.handle(event):
                        send("LOGOUT")
                        drain()
                        self.logged_user = ""
                        self.logged_role = ""
                        self.set_screen("login")
                        notif.show("Logged out.")
                    btns = self.dash_btns_admin if self.logged_role=="admin" else self.dash_btns_user
                    tgts = self.dash_targets_admin if self.logged_role=="admin" else self.dash_targets_user
                    for b, tgt in zip(btns, tgts):
                        if b.handle(event):
                            self.set_screen(tgt)

                # ── Back buttons across screens ──
                elif sn in ("rooms","book","my_bookings","all_bookings",
                            "manage_rooms","manage_users"):
                    # back handled inside draw via returned button
                    pass

                # ── Book ──
                if sn == "book":
                    if self.btn_book.handle(event):
                        try:
                            st = int(self.book_st.text)
                            et = int(self.book_et.text)
                        except ValueError:
                            notif.show("Start/End time must be integers", ok=False)
                            continue
                        send(f"RESERVE|{self.book_bld.text}|{self.book_rid.text}|"
                             f"{self.book_date.text}|{st}|{et}|{self.book_purp.text}")
                        lines = drain()
                        ok  = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        notif.show(msg.replace("OK:","").replace("ERROR:",""), ok=ok)
                        if ok:
                            for f in [self.book_bld, self.book_rid, self.book_date,
                                      self.book_st, self.book_et, self.book_purp]:
                                f.text = ""

                # ── My Bookings – filter & cancel ──
                if sn == "my_bookings":
                    if self.btn_filter.handle(event):
                        self.refresh_my_bookings(self.filter_date_inp.text)
                    if self.btn_cancel.handle(event):
                        try:
                            cst = int(self.cancel_st.text)
                        except ValueError:
                            notif.show("Start time must be an integer", ok=False)
                            continue
                        send(f"CANCEL|{self.cancel_bld.text}|{self.cancel_rid.text}|"
                             f"{self.cancel_dt.text}|{cst}")
                        lines = drain()
                        ok  = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        notif.show(msg.replace("OK:","").replace("ERROR:",""), ok=ok)
                        if ok:
                            self.refresh_my_bookings()

                # ── Manage Rooms ──
                if sn == "manage_rooms":
                    if self.btn_add_room.handle(event):
                        try:
                            cap = int(self.mr_cap.text)
                        except ValueError:
                            notif.show("Capacity must be an integer", ok=False)
                            continue
                        send(f"ADD_ROOM|{self.mr_bld.text}|{self.mr_rid.text}|"
                             f"{self.mr_desc.text}|{cap}")
                        lines = drain()
                        ok  = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        notif.show(msg.replace("OK:","").replace("ERROR:",""), ok=ok)
                        if ok: self.refresh_rooms()
                    if self.btn_rem_room.handle(event):
                        send(f"REMOVE_ROOM|{self.rem_bld.text}|{self.rem_rid.text}")
                        lines = drain()
                        ok  = any(l.startswith("OK:") for l in lines)
                        msg = lines[0] if lines else "No response"
                        notif.show(msg.replace("OK:","").replace("ERROR:",""), ok=ok)
                        if ok: self.refresh_rooms()

            # ── Draw current screen ──────────────────────────────────────────────
            sn = self.screen_name
            back_btn_obj = None

            if sn == "login":
                self.draw_login(dt)
            elif sn == "register":
                self.draw_register(dt)
            elif sn == "dashboard":
                self.draw_dashboard()
            elif sn == "rooms":
                back_btn_obj = self.draw_rooms()
            elif sn == "book":
                back_btn_obj = self.draw_book(dt)
            elif sn == "my_bookings":
                back_btn_obj = self.draw_my_bookings(dt)
            elif sn == "all_bookings":
                back_btn_obj = self.draw_all_bookings()
            elif sn == "manage_rooms":
                back_btn_obj = self.draw_manage_rooms(dt)
            elif sn == "manage_users":
                back_btn_obj = self.draw_manage_users()

            # Back button click (handled here so it applies to all inner screens)
            if back_btn_obj:
                for event in events:
                    if back_btn_obj.handle(event):
                        self.set_screen("dashboard")

            notif.draw(screen)
            pygame.display.flip()

        send("EXIT")
        proc.terminate()
        pygame.quit()

if __name__ == "__main__":
    App().run()
