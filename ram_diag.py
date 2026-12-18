"""
AllMakesFree - Windows desktop app for Dodge, Ram, Chrysler and Jeep vehicles from 1994 on: cars,
minivans, SUVs, vans and pickups (including every generation of Ram 1500 / 2500 / 3500), gas and diesel.

Auto-detects an ELM327-compatible OBD-II adapter (USB or Bluetooth COM port), reads/clears codes,
streams live data, runs a health scan, and gives maintenance, upgrade, settings and privacy guidance.
"""
import csv
import datetime
import json
import os
import queue
import sys
import time
import tkinter as tk
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from tkinter import filedialog, messagebox, ttk

import webbrowser
from urllib.parse import quote_plus

import icon as logo
import knowledge as kb
import vehicles as vh
import waiver
from obd_link import (OBD, OBDError, PIDS, SIM_PROFILES, SerialTransport, SimulatedTransport,
                      auto_detect, list_serial_ports)
from ui_widgets import (ACCENT, BAD, BG, BLUE, BORDER, CARD, CARD2, F, FS, MUTED, OK, ORANGE, SEV_COLOR,
                        SIDEBAR, TEXT, WARN, Dot, FlatButton, Gauge, Sparkline, Toast, TrimBar, apply_theme,
                        card, dark_text, draw_truck, init_scaling, label, px, scrolled)

APP = "AllMakesFree"
SEV_TEXT = {3: "URGENT", 2: "Fix soon", 1: "Monitor", 0: "OK"}
VERSION = "1.0.0"
# Legal documents shipped inside the .exe (PyInstaller --add-data) so a lone .exe carries them too.
LEGAL_DOCS = [("LICENSE", "License (MIT)"), ("THIRD_PARTY_NOTICES.md", "Third-party notices"),
              ("DISCLAIMER.md", "Disclaimer"), ("PRIVACY.md", "Privacy"), ("TRADEMARKS.md", "Trademarks")]


def read_legal(name):
    for base in (getattr(sys, "_MEIPASS", None), os.path.dirname(os.path.abspath(__file__))):
        if base and os.path.exists(os.path.join(base, name)):
            with open(os.path.join(base, name), encoding="utf-8") as fh:
                return fh.read()
    return f"{name} is missing from this copy. It's included in the release zip and on the project's GitHub page."


FOOT_TEXT ="Generic OBD-II · read-only\nexcept 'Clear codes'"
# Shown in the bottom-left corner; clicking it opens the verse.
VERSE_TEXT = "\"The truth will set you free.\"\nJohn 8:32"
VERSE_URL = "https://www.bible.com/bible/59/JHN.8.32.ESV"
CFG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "AllMakesFree")
CFG_FILE = os.path.join(CFG_DIR, "config.json")
DEFAULT_CFG = {"auto_connect": True, "auto_reconnect": True, "units_us": True, "mileage": 120000,
               "port": None, "baud": 38400}
NAV = [("dashboard", "Dashboard", "◉"), ("codes", "Trouble Codes", "⚠"), ("live", "Live Data", "∿"),
       ("health", "Health Report", "♥"), ("maint", "Maintenance & Upgrades", "⚒"),
       ("settings", "Vehicle Settings", "⚙"), ("privacy", "Privacy & Data", "◈"),
       ("log", "Connection Log", "≡")]
SCAN_PIDS = [0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0B, 0x0C, 0x0D, 0x0F, 0x1F, 0x23, 0x33, 0x3C, 0x3E, 0x42]


def load_cfg():
    try:
        with open(CFG_FILE) as fh:
            return {**DEFAULT_CFG, **json.load(fh)}
    except Exception:
        return dict(DEFAULT_CFG)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP)
        init_scaling(self)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(px(1280), sw - 40), min(px(820), sh - 90)
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 3)}")
        self.minsize(min(px(1080), sw - 40), min(px(680), sh - 90))
        apply_theme(self)
        # Scrolling the page over a dropdown must not silently change the vehicle (Tk scrolls values by default)
        self.unbind_class("TCombobox", "<MouseWheel>")
        try:
            self._win_icon = logo.window_icon(self, 64)
            self.iconphoto(True, self._win_icon)
        except Exception:
            pass
        self.cfg = load_cfg()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.q = queue.Queue()
        self.obd = None
        self.connecting = False
        self.vehicle = vh.Vehicle()
        self.vehicle.check_consistency()
        self.history = {}
        self.dtcs, self.monitors, self.voltage, self.findings = [], None, None, []
        self.live_running = False
        self.live_minmax = {}
        self.csv_file = self.csv_writer = None
        self.selected_live = None
        self.tweak_checked = set()
        self.current_page = None
        self.badge_colors = {}
        self.units_us = tk.BooleanVar(value=self.cfg["units_us"])
        self.var_auto = tk.BooleanVar(value=self.cfg["auto_connect"])
        self.var_reconnect = tk.BooleanVar(value=self.cfg["auto_reconnect"])

        self._layout()
        self.toast = Toast(self)
        self.show_page("dashboard")
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(100, self._pump)
        self.after(33, self._animate)
        self.withdraw()
        self.after(10, self.show_waiver)

    # ================================================================== waiver
    def show_waiver(self):
        d = tk.Toplevel(self, bg=CARD)
        self.waiver_dlg = d
        d.title(f"{APP} - {waiver.WAIVER_TITLE}")
        w, h = px(760), min(px(680), self.winfo_screenheight() - 80)
        d.geometry(f"{w}x{h}+{(self.winfo_screenwidth() - w) // 2}+{max(0, (self.winfo_screenheight() - h) // 3)}")
        d.protocol("WM_DELETE_WINDOW", self.on_close)
        d.attributes("-topmost", True)
        head = tk.Frame(d, bg=CARD)
        head.pack(fill="x", padx=20, pady=(18, 6))
        self._logo_waiver = logo.photoimage(self, px(40), CARD)
        tk.Label(head, image=self._logo_waiver, bg=CARD).pack(side="left", padx=(0, 6))
        tk.Label(head, text="AllMakes", bg=CARD, fg=TEXT, font=(FS, 18)).pack(side="left")
        tk.Label(head, text="Free", bg=CARD, fg=ACCENT, font=(FS, 18)).pack(side="left")
        label(head, f"   {waiver.WAIVER_TITLE}", 12, MUTED, bg=CARD).pack(side="left", pady=(6, 0))
        bot = tk.Frame(d, bg=CARD)
        bot.pack(side="bottom", fill="x", padx=20, pady=(8, 16))
        fr, t = scrolled(d, lambda m: dark_text(m))
        fr.pack(fill="both", expand=True, padx=20)
        t.config(bg=CARD2)
        t.insert("end", waiver.WAIVER_TEXT)
        t.config(state="disabled")
        agree = tk.BooleanVar(value=False)
        btn = FlatButton(bot, "I Agree", self._accept_waiver)
        btn.set_enabled(False)
        ttk.Checkbutton(bot, text="I have read and agree to the terms above", variable=agree,
                        command=lambda: btn.set_enabled(agree.get())).pack(side="left")
        btn.pack(side="right")
        FlatButton(bot, "Decline", self.on_close, kind="secondary").pack(side="right", padx=8)

    def _accept_waiver(self):
        self.cfg["waiver"] = {"version": waiver.WAIVER_VERSION,
                              "accepted": datetime.datetime.now().isoformat(timespec="seconds")}
        self.save_cfg()
        self.waiver_dlg.destroy()
        self.deiconify()
        self.lift()
        if self.cfg["auto_connect"]:
            self.after(600, lambda: self.auto_connect(silent=True))

    # ================================================================== infrastructure
    def save_cfg(self):
        self.cfg.update(units_us=self.units_us.get(), auto_connect=self.var_auto.get(),
                        auto_reconnect=self.var_reconnect.get())
        try:
            os.makedirs(CFG_DIR, exist_ok=True)
            with open(CFG_FILE, "w") as fh:
                json.dump(self.cfg, fh, indent=1)
        except Exception:
            pass

    def log(self, text):
        self.q.put(("log", text))

    def progress(self, text, frac=None):
        self.q.put(("progress", (text, frac)))

    def _pump(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "log":
                    self.log_text.insert("end", f"{datetime.datetime.now():%H:%M:%S}  {data}\n")
                    if float(self.log_text.index("end")) > 4000:
                        self.log_text.delete("1.0", "500.0")
                    self.log_text.see("end")
                elif kind == "progress":
                    text, frac = data
                    self.conn_msg.config(text=text) if self.connecting else None
                    self.scan_status.config(text=text)
                    if frac is not None:
                        self.scan_bar["value"] = frac * 100
        except queue.Empty:
            pass
        self.after(80, self._pump)

    def _animate(self):
        for g in self.gauges.values():
            g.tick()
        for b in self.trim_bars:
            b.tick()
        self.score_gauge.tick()
        self.after(33, self._animate)

    def run_bg(self, fn, done=None, on_err=None, quiet=False):
        fut = self.executor.submit(fn)

        def check():
            if not fut.done():
                self.after(30, check)
                return
            err = fut.exception()
            if err:
                self.log(f"ERROR: {err}")
                if on_err:
                    on_err(err)
                elif not quiet:
                    self.toast.show(str(err), BAD, 6000)
            elif done:
                done(fut.result())
        self.after(30, check)

    def need_conn(self):
        if not self.obd:
            self.toast.show("Connect first: click Auto Connect on the Dashboard (or try a Demo vehicle).", ORANGE)
            self.show_page("dashboard")
            return False
        return True

    @property
    def us(self):
        return self.units_us.get()

    def fmt(self, key, val):
        if val is None:
            return "-", ""
        unit = "kPa" if key == "boost" else ("V" if key in ("batt", None) else PIDS[key][1])
        if self.us:
            if unit == "C":
                return f"{val * 9 / 5 + 32:.0f}", "F"
            if unit == "km/h":
                return f"{val * 0.621371:.0f}", "mph"
            if unit == "km":
                return f"{val * 0.621371:.0f}", "mi"
            if unit == "kPa":
                if key in ("boost", 0x23, 0x0A):
                    return f"{val * 0.145038:.1f}", "psi"
                return f"{val * 0.2953:.1f}", "inHg"
        if key == 0x23:
            return f"{val / 1000:.1f}", "MPa"
        if unit in ("rpm", "s", "km", "km/h", ""):
            return f"{val:.0f}", unit
        if unit == "V":
            return f"{val:.2f}", unit
        return f"{val:.1f}", unit

    def conv(self, key, val):
        s, u = self.fmt(key, val)
        try:
            return float(s), u
        except ValueError:
            return None, u

    # ================================================================== layout
    def _layout(self):
        side = tk.Frame(self, bg=SIDEBAR, width=px(230))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        brand = tk.Frame(side, bg=SIDEBAR)
        brand.pack(fill="x", padx=18, pady=(20, 18))
        nm = tk.Frame(brand, bg=SIDEBAR)
        nm.pack(anchor="w")
        self._logo_side = logo.photoimage(self, px(40), SIDEBAR)
        tk.Label(nm, image=self._logo_side, bg=SIDEBAR).pack(side="left", padx=(0, 6))
        tk.Label(nm, text="AllMakes", bg=SIDEBAR, fg=TEXT, font=(FS, 16)).pack(side="left")
        tk.Label(nm, text="Free", bg=SIDEBAR, fg=ACCENT, font=(FS, 16)).pack(side="left", padx=(4, 0))
        tk.Label(brand, text="Dodge · Ram · Chrysler · Jeep", bg=SIDEBAR, fg=MUTED, font=(F, 10)).pack(anchor="w")
        self.nav_items = {}
        for key, text, icon in NAV:
            row = tk.Frame(side, bg=SIDEBAR, cursor="hand2")
            row.pack(fill="x", padx=10, pady=1)
            bar = tk.Frame(row, bg=SIDEBAR, width=3)
            bar.pack(side="left", fill="y")
            ic = tk.Label(row, text=icon, bg=SIDEBAR, fg=MUTED, font=(F, 12), width=2)
            ic.pack(side="left", padx=(8, 4), pady=8)
            tx = tk.Label(row, text=text, bg=SIDEBAR, fg=MUTED, font=(F, 10), anchor="w")
            tx.pack(side="left", fill="x", expand=True)
            badge = tk.Label(row, text="", bg=SIDEBAR, fg="white", font=(FS, 8))
            badge.pack(side="right", padx=8)
            for w in (row, ic, tx, badge):
                w.bind("<Button-1>", lambda e, k=key: self.show_page(k))
                w.bind("<Enter>", lambda e, k=key: self._nav_hover(k, True))
                w.bind("<Leave>", lambda e, k=key: self._nav_hover(k, False))
            self.nav_items[key] = (row, bar, ic, tx, badge)
        foot = tk.Frame(side, bg=SIDEBAR)
        foot.pack(side="bottom", fill="x", padx=18, pady=16)
        tk.Checkbutton(foot, text="US units", variable=self.units_us, command=self.on_units, bg=SIDEBAR, fg=MUTED,
                       selectcolor=CARD2, activebackground=SIDEBAR, activeforeground=TEXT, font=(F, 9)).pack(anchor="w")
        tk.Label(foot, text=FOOT_TEXT, bg=SIDEBAR, fg="#5d6673", font=(F, 8), justify="left").pack(anchor="w", pady=(6, 0))
        about = tk.Label(foot, text="About & licenses", bg=SIDEBAR, fg=MUTED, font=(F, 8, "underline"), cursor="hand2")
        about.pack(anchor="w", pady=(4, 0))
        about.bind("<Button-1>", lambda _e: self.show_about())
        self.verse = tk.Label(foot, text=VERSE_TEXT, bg=SIDEBAR, fg=WARN, font=(F, 10, "italic"), justify="left",
                              cursor="hand2")
        self.verse.pack(anchor="w", pady=(8, 0))
        self.verse.bind("<Button-1>", lambda _e: webbrowser.open(VERSE_URL))  # opens only when clicked

        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True)
        top = tk.Frame(main, bg=BG)
        top.pack(fill="x", padx=24, pady=(16, 8))
        self.page_title = tk.Label(top, text="", bg=BG, fg=TEXT, font=(FS, 18))
        self.page_title.pack(side="left")
        pill = tk.Frame(top, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        pill.pack(side="right")
        self.top_dot = Dot(pill, BAD, bg=CARD)
        self.top_dot.pack(side="left", padx=(12, 6), pady=8)
        self.top_status = tk.Label(pill, text="Not connected", bg=CARD, fg=TEXT, font=(FS, 9))
        self.top_status.pack(side="left", padx=(0, 12))
        self.top_vehicle = tk.Label(top, text="", bg=BG, fg=MUTED, font=(F, 10))
        self.top_vehicle.pack(side="right", padx=14)

        self.stack = tk.Frame(main, bg=BG)
        self.stack.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.pages = {}
        for key, builder in (("dashboard", self._page_dashboard), ("codes", self._page_codes),
                             ("live", self._page_live), ("health", self._page_health),
                             ("maint", self._page_maint), ("settings", self._page_settings),
                             ("privacy", self._page_privacy), ("log", self._page_log)):
            f = tk.Frame(self.stack, bg=BG)
            f.place(relx=0, rely=0, relwidth=1, relheight=1)
            builder(f)
            self.pages[key] = f
        self.refresh_vehicle()

    def _nav_hover(self, key, on):
        if key == self.current_page:
            return
        row, bar, ic, tx, badge = self.nav_items[key]
        for w in (row, ic, tx) + (() if badge.cget("text") else (badge,)):
            w.config(bg=CARD if on else SIDEBAR)

    def show_page(self, key):
        self.current_page = key
        for k, (row, bar, ic, tx, badge) in self.nav_items.items():
            sel = k == key
            for w in (row, ic, tx):
                w.config(bg=CARD2 if sel else SIDEBAR)
            badge.config(bg=self.badge_colors.get(k) if badge.cget("text") else (CARD2 if sel else SIDEBAR))
            bar.config(bg=ACCENT if sel else SIDEBAR)
            ic.config(fg=ACCENT if sel else MUTED)
            tx.config(fg=TEXT if sel else MUTED, font=(FS if sel else F, 10))
        self.pages[key].tkraise()
        self.page_title.config(text=dict((k, t) for k, t, _ in NAV)[key])

    def set_badge(self, key, text, color=BAD):
        row, bar, ic, tx, badge = self.nav_items[key]
        self.badge_colors[key] = color
        badge.config(text=f" {text} " if text else "", bg=color if text else row.cget("bg"))

    # ================================================================== dashboard
    def _page_dashboard(self, p):
        p.columnconfigure(0, weight=1, uniform="a")
        p.columnconfigure(1, weight=1, uniform="a")
        p.rowconfigure(2, weight=1)

        hero = tk.Frame(p, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        hero.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        sc = 0.78 * px(100) / 100
        cv = tk.Canvas(hero, width=int(330 * sc), height=int(134 * sc), bg=CARD, highlightthickness=0)
        cv.pack(side="right", padx=(0, px(24)), pady=px(8))
        draw_truck(cv, 6 * sc, 0, sc)
        txt = tk.Frame(hero, bg=CARD)
        txt.pack(side="left", fill="both", expand=True, padx=px(20), pady=px(10))
        nm = tk.Frame(txt, bg=CARD)
        nm.pack(anchor="w")
        tk.Label(nm, text="AllMakes", bg=CARD, fg=TEXT, font=(FS, 22)).pack(side="left")
        tk.Label(nm, text="Free", bg=CARD, fg=ACCENT, font=(FS, 22)).pack(side="left")
        label(txt, "Free diagnostics for Dodge, Ram, Chrysler and Jeep, 1994 to 2026: cars, minivans, SUVs, vans "
                   "and pickups, gas and diesel. OBD-II on 1996 and newer; code lookup for 1994-1995.", 10, MUTED,
              bg=CARD, wraplength=640).pack(anchor="w", pady=(2, 0))
        self.hero_status = label(txt, "Plug in your adapter and turn the key to RUN.", 10, TEXT, bg=CARD)
        self.hero_status.pack(anchor="w", pady=(6, 0))

        c = card(p, "Connection")
        c.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        b = c.body
        row = tk.Frame(b, bg=CARD)
        row.pack(fill="x")
        self.conn_dot = Dot(row, BAD, bg=CARD)
        self.conn_dot.pack(side="left")
        self.conn_state = label(row, "Not connected", 13, bold=True)
        self.conn_state.pack(side="left", padx=8)
        self.conn_msg = label(b, "Plug the adapter in, turn the key to RUN, then click Auto Connect. "
                                 "USB and paired Bluetooth adapters are found automatically.", 9, MUTED, wraplength=470)
        self.conn_msg.pack(fill="x", pady=(6, 10))
        btns = tk.Frame(b, bg=CARD)
        btns.pack(fill="x")
        self.btn_auto = FlatButton(btns, "Auto Connect", self.auto_connect)
        self.btn_auto.pack(side="left")
        FlatButton(btns, "Choose port...", self.manual_dialog, kind="secondary").pack(side="left", padx=8)
        self.demo_var = tk.StringVar(value="2015 Ram 1500 3.6L Pentastar")
        demo = tk.Frame(b, bg=CARD)
        demo.pack(fill="x", pady=(12, 0))
        label(demo, "No vehicle handy?", 9, MUTED).pack(side="left")
        ttk.Combobox(demo, textvariable=self.demo_var, values=list(SIM_PROFILES), state="readonly",
                     width=30).pack(side="left", padx=6)
        FlatButton(demo, "Try demo", self.demo_connect, kind="ghost", small=True).pack(side="left")

        v = card(p, "Vehicle")
        v.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        vb = v.body
        self.veh_title = label(vb, "", 13, bold=True)
        self.veh_title.pack(fill="x")
        self.veh_vin = label(vb, "VIN: -", 9, MUTED)
        self.veh_vin.pack(fill="x", pady=(2, 8))
        grid = tk.Frame(vb, bg=CARD)
        grid.pack(fill="x")
        self.var_make = tk.StringVar()
        self.var_year = tk.StringVar()
        self.var_model = tk.StringVar()
        self.var_engine = tk.StringVar()
        self.var_trans = tk.StringVar()
        # (name, variable, values, width, row, column, columns spanned)
        fields = [("Make", self.var_make, vh.MAKES, 10, 0, 0, 1),
                  ("Year", self.var_year, [str(y) for y in range(1994, vh.LATEST_YEAR + 1)], 7, 0, 1, 1),
                  ("Model", self.var_model, [], 17, 0, 2, 1),
                  ("Engine", self.var_engine, [], 34, 2, 0, 2),
                  ("Transmission", self.var_trans, list(vh.TRANSMISSIONS.values()), 30, 2, 2, 1)]
        self.veh_boxes = {}
        for name, var, vals, w, r, col, span in fields:
            label(grid, name, 9, MUTED).grid(row=r, column=col, columnspan=span, sticky="w", padx=(0, 10))
            cb = ttk.Combobox(grid, textvariable=var, values=vals, state="readonly", width=w)
            cb.grid(row=r + 1, column=col, columnspan=span, sticky="w", padx=(0, 10), pady=(0, 6))
            cb.bind("<<ComboboxSelected>>", lambda e, n=name: self.on_vehicle_edit(e, n))
            self.veh_boxes[name] = cb
        self.veh_notes = label(vb, "", 9, WARN, wraplength=470)
        self.veh_notes.pack(fill="x", pady=(4, 0))

        g = card(p, "Live gauges")
        g.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.btn_live_dash = FlatButton(g.header, "Start live", self.toggle_live, kind="secondary", small=True)
        self.btn_live_dash.pack(side="right")
        FlatButton(g.header, "Health scan", lambda: (self.show_page("health"), self.run_scan()), kind="ghost",
                   small=True).pack(side="right", padx=6)
        FlatButton(g.header, "Read codes", lambda: (self.show_page("codes"), self.read_codes()), kind="ghost",
                   small=True).pack(side="right")
        gr = tk.Frame(g.body, bg=CARD)
        gr.pack(fill="x", pady=(6, 0))
        self.gauges = {}
        for key, title in (("rpm", "Engine RPM"), ("speed", "Speed"), ("coolant", "Coolant"),
                           ("batt", "Battery"), ("load", "Engine load"), ("aux", "Intake air")):
            gg = Gauge(gr, title, "", 0, 100, size=158)
            gg.pack(side="left", expand=True)
            self.gauges[key] = gg
        tr = tk.Frame(g.body, bg=CARD)
        tr.pack(fill="x", pady=(10, 0))
        self.trim_bars = [TrimBar(tr, "Fuel trim bank 1 (short + long)", 420), TrimBar(tr, "Fuel trim bank 2 (short + long)", 420)]
        for t in self.trim_bars:
            t.pack(side="left", expand=True)
        self.trim_frame = tr
        self.trend_frame = tk.Frame(g.body, bg=CARD)
        self.trend_frame.pack(fill="both", expand=True, pady=(12, 0))
        self.trend_frame.columnconfigure(0, weight=1)
        self.trend_frame.columnconfigure(1, weight=1)
        self.trend_frame.rowconfigure(0, weight=1)
        self.trends = []
        for i in range(2):
            sp = Sparkline(self.trend_frame, 90)
            sp.grid(row=0, column=i, sticky="nsew", padx=(0, 8) if i == 0 else (8, 0))
            sp.title = ("Engine RPM - trend", "Coolant - trend")[i] + " (starts with live data)"
            self.trends.append(sp)
        self.configure_gauges()

    def configure_gauges(self):
        us, diesel = self.us, self.vehicle.kind == "diesel"
        G = self.gauges
        G["rpm"].configure_range(0, 4500 if diesel else 6500, [(0, 3200 if diesel else 5200, BLUE), (3200 if diesel else 5200, 99999, BAD)])
        G["speed"].configure_range(0, 100 if us else 160, [])
        G["speed"].itemconfig(G["speed"].unit_t, text="mph" if us else "km/h")
        if us:
            G["coolant"].configure_range(100, 260, [(0, 160, BLUE), (160, 230, OK), (230, 245, ORANGE), (245, 999, BAD)])
        else:
            G["coolant"].configure_range(40, 125, [(0, 70, BLUE), (70, 110, OK), (110, 118, ORANGE), (118, 999, BAD)])
        G["coolant"].itemconfig(G["coolant"].unit_t, text="F" if us else "C")
        G["batt"].configure_range(10, 16, [(0, 12.2, BAD), (12.2, 13.2, WARN), (13.2, 15.0, OK), (15.0, 99, BAD)])
        G["batt"].digits = 1
        G["batt"].itemconfig(G["batt"].unit_t, text="V")
        G["load"].configure_range(0, 100, [(0, 80, BLUE), (80, 101, ORANGE)])
        G["load"].itemconfig(G["load"].unit_t, text="%")
        aux = G["aux"]
        if self.show_boost():
            aux.itemconfig(aux.find_all()[-1], text="Boost")
            aux.configure_range(0, 35 if us else 240, [(0, 99999, BLUE)])
            aux.itemconfig(aux.unit_t, text="psi" if us else "kPa")
            aux.digits = 1
        else:
            aux.itemconfig(aux.find_all()[-1], text="Intake air")
            aux.configure_range(0, 180 if us else 80, [(0, 99999, BLUE)])
            aux.itemconfig(aux.unit_t, text="F" if us else "C")
            aux.digits = 0
        if diesel:
            self.trim_frame.pack_forget()  # diesels have no fuel trims
        elif not self.trim_frame.winfo_manager():
            self.trim_frame.pack(fill="x", pady=(10, 0), before=self.trend_frame)

    def show_boost(self):
        """Boost gauge for turbo/supercharged engines that report manifold pressure; else intake air."""
        sup = self.obd.supported if self.obd else {0x0B}
        return self.vehicle.boosted and 0x0B in sup

    def update_gauges(self, vals):
        G = self.gauges

        def put(g, key, v):
            if v is not None:
                x, _ = self.conv(key, v)
                if x is not None:
                    G[g].set(x)
        put("rpm", 0x0C, vals.get(0x0C))
        put("speed", 0x0D, vals.get(0x0D))
        put("coolant", 0x05, vals.get(0x05))
        if vals.get("batt") or vals.get(0x42):
            G["batt"].set(vals.get("batt") or vals.get(0x42))
        put("load", 0x04, vals.get(0x04))
        if self.show_boost():
            if vals.get(0x0B) is not None:
                put("aux", "boost", max(0, vals[0x0B] - (vals.get(0x33) or 101)))
        else:
            put("aux", 0x0F, vals.get(0x0F))
        if self.vehicle.kind != "diesel":
            for bar, (s, l) in zip(self.trim_bars, ((0x06, 0x07), (0x08, 0x09))):
                if vals.get(s) is not None and vals.get(l) is not None:
                    bar.set(vals[s] + vals[l])

    def on_units(self):
        self.save_cfg()
        self.configure_gauges()
        self.live_minmax.clear()
        self.refresh_maint()

    # ================================================================== vehicle
    def refresh_vehicle(self):
        v = self.vehicle
        self.var_make.set(v.make)
        self.var_year.set(str(v.year or ""))
        self.var_model.set(v.model)
        self.var_engine.set(v.engine_label)
        if hasattr(self, "veh_boxes"):  # only list what this make offered in this year
            self.veh_boxes["Model"].config(values=vh.models_for(v.make, v.year) or vh.models_for(v.make))
            self.veh_boxes["Engine"].config(values=[vh.ENGINES[k][0] for k in vh.engines_for(v.make, v.model, v.year)])
        self.var_trans.set(vh.TRANSMISSIONS[v.trans])
        self.veh_title.config(text=v.title)
        self.veh_vin.config(text=f"VIN: {v.vin or ('not reported by this vehicle' if v.connected else 'not read yet')}")
        self.veh_notes.config(text="\n".join(v.notes))
        self.top_vehicle.config(text=v.title if self.obd else "")
        if hasattr(self, "gauges"):
            self.configure_gauges()
        if hasattr(self, "maint_tree"):
            self.refresh_maint()
            self.refresh_tweaks()
            self.refresh_privacy()

    def on_vehicle_edit(self, _e=None, field=None):
        v = self.vehicle
        try:
            v.year = int(self.var_year.get())
        except ValueError:
            pass
        v.make = self.var_make.get() or v.make
        v.model = self.var_model.get()
        v.engine = vh.ENGINE_LABELS[self.var_engine.get()]
        v.trans = vh.TRANS_LABELS[self.var_trans.get()]
        v.fix_choices()  # a new make or year may not have offered the chosen model or engine
        if field != "Transmission":
            v.trans = vh.guess_trans(v.year, v.engine, v.model, v.make)
        v.check_consistency()
        self.refresh_vehicle()
        self.toast.show(f"Vehicle set to {v.title}. Advice updated.", BLUE, 2500)

    # ================================================================== connecting
    def set_conn_ui(self, state, text, msg=None):
        color = {"off": BAD, "busy": ORANGE, "on": OK}[state]
        for dot in (self.conn_dot, self.top_dot):
            dot.set(color, pulse=(state == "busy"))
        self.conn_state.config(text=text)
        self.top_status.config(text=text)
        self.hero_status.config(
            text={"on": f"Connected to your {self.vehicle.title}. Gauges are live.",
                  "busy": "Looking for your adapter...",
                  "off": "Plug in your adapter and turn the key to RUN."}[state],
            fg={"on": OK, "busy": WARN, "off": TEXT}[state])
        if msg is not None:
            self.conn_msg.config(text=msg)
        self.btn_auto.config(text="Disconnect" if state == "on" else "Auto Connect")
        self.btn_auto.command = self.disconnect if state == "on" else self.auto_connect
        self.btn_auto.set_enabled(state != "busy")

    def _connect_with(self, make_transport, silent=False, on_fail=None):
        if self.connecting or self.obd:
            return
        self.connecting = True
        self.set_conn_ui("busy", "Connecting...", "Looking for your OBD-II adapter...")

        def work():
            t = make_transport()
            obd = OBD(t, log=self.log)
            try:
                obd.connect(progress=self.progress)
                self.progress("Reading VIN...")
                vin = obd.read_vin()
                volts = obd.battery_voltage()
            except Exception:
                obd.close()
                raise
            return obd, vin, volts

        def done(res):
            self.connecting = False
            self.on_connected(*res)

        def failed(err):
            self.connecting = False
            first = str(err).split("\n\n")[0]
            more = " Check the key is in RUN and the HS/MS switch (if any) is on HS. The Vehicle card notes and " \
                   "the Connection Log have more details." if "\n" in str(err) else ""
            self.set_conn_ui("off", "Not connected", first + more)
            if on_fail:
                on_fail(err)
            elif not silent:
                self.toast.show(str(err).split("\n")[0], BAD, 6000)
            else:
                self.toast.show("No adapter found yet. Click Auto Connect when it's plugged in, or try a demo vehicle.", ORANGE, 5000)
        self.run_bg(work, done, on_err=failed)

    def auto_connect(self, silent=False):
        pref = {"port": self.cfg.get("port"), "baud": self.cfg.get("baud")} if self.cfg.get("port") else None
        self._connect_with(lambda: auto_detect(pref, log=self.log, progress=self.progress), silent)

    def demo_connect(self):
        if self.obd:
            self.disconnect()
        prof = self.demo_var.get()
        p = SIM_PROFILES[prof]
        v = self.vehicle  # set the vehicle from the demo profile (older demo vehicles report no VIN, like real ones)
        v.vin, v._vin_notes = None, []
        v.year, v.engine, v.model, v.make = p["year"], p["engine"], p["model"], p.get("make", "Ram")
        v.trans = vh.guess_trans(v.year, v.engine, v.model, v.make)
        v.check_consistency()
        self.refresh_vehicle()
        self._connect_with(lambda: SimulatedTransport(prof))

    def show_about(self):
        """Shows the license, third-party notices and other legal documents bundled inside the app, so the
        .exe downloaded on its own carries everything the release zip does."""
        d = tk.Toplevel(self, bg=CARD)
        d.title(f"About {APP}")
        d.geometry(f"{px(820)}x{px(600)}")
        d.transient(self)
        try:
            d.iconphoto(False, self._win_icon)
        except Exception:
            pass
        head = tk.Frame(d, bg=CARD)
        head.pack(fill="x", padx=16, pady=(14, 4))
        label(head, f"{APP} {VERSION}", 14, bold=True, bg=CARD).pack(anchor="w")
        label(head, f"Copyright © 2026 The {APP} Author(s). Free and open source under the MIT License. "
                    "Provided \"as is\", without warranty, at your own risk.", 9, MUTED, bg=CARD,
              wraplength=760).pack(anchor="w", pady=(2, 0))
        tabs = tk.Frame(d, bg=CARD)
        tabs.pack(fill="x", padx=16, pady=(8, 6))
        fr, text = scrolled(d, lambda m: dark_text(m))
        text.config(bg=CARD2, font=("Consolas", 9))
        fr.pack(fill="both", expand=True, padx=16)

        def show(name):
            text.config(state="normal")
            text.delete("1.0", "end")
            text.insert("end", read_legal(name))
            text.config(state="disabled")
            text.yview_moveto(0)
            for n, b in buttons.items():  # highlight the open document
                b.c_norm = "#1e64a8" if n == name else CARD2
                b.config(bg=b.c_norm)
        buttons = {}
        for name, title in LEGAL_DOCS:
            buttons[name] = FlatButton(tabs, title, lambda n=name: show(n), kind="secondary", small=True)
            buttons[name].pack(side="left", padx=(0, 6))
        bottom = tk.Frame(d, bg=CARD)
        bottom.pack(fill="x", padx=16, pady=12)
        FlatButton(bottom, "Close", d.destroy).pack(side="right")
        show(LEGAL_DOCS[0][0])

    def manual_dialog(self):
        d = tk.Toplevel(self, bg=CARD)
        d.title("Choose adapter port")
        d.geometry(f"{px(620)}x{px(380)}")
        d.transient(self)
        d.grab_set()
        label(d, "Select your adapter's port", 12, bold=True).pack(anchor="w", padx=16, pady=(14, 4))
        label(d, "Bluetooth: use the 'Outgoing' port of your paired adapter. Greyed ports are Bluetooth incoming ports.",
              9, MUTED, wraplength=580).pack(anchor="w", padx=16)
        tree = ttk.Treeview(d, columns=("port", "kind", "desc"), show="headings", height=7)
        for c, w, t in (("port", 80, "Port"), ("kind", 90, "Type"), ("desc", 400, "Description")):
            tree.heading(c, text=t)
            tree.column(c, width=px(w), anchor="w")
        tree.tag_configure("bad", foreground="#5d6673")
        for dev, desc, kind, usable in list_serial_ports():
            tree.insert("", "end", iid=dev, values=(dev, kind, desc), tags=(() if usable else ("bad",)))
        tree.pack(fill="both", expand=True, padx=16, pady=10)
        row = tk.Frame(d, bg=CARD)
        row.pack(fill="x", padx=16, pady=(0, 14))
        label(row, "Baud", 9, MUTED).pack(side="left")
        baud = tk.StringVar(value=str(self.cfg.get("baud") or 38400))
        ttk.Combobox(row, textvariable=baud, values=["38400", "115200", "9600", "57600", "230400", "500000"],
                     width=10).pack(side="left", padx=6)

        def go():
            sel = tree.selection()
            if not sel:
                return
            port, b = sel[0], int(baud.get())
            d.destroy()
            self._connect_with(lambda: SerialTransport(port, b))
        FlatButton(row, "Connect", go).pack(side="right")
        FlatButton(row, "Cancel", d.destroy, kind="secondary").pack(side="right", padx=8)

    def on_connected(self, obd, vin, volts):
        self.obd = obd
        self.voltage = volts
        self.history.clear()
        self.live_minmax.clear()
        demo = obd.t.port == "DEMO"
        if vin and not demo:
            self.vehicle.apply_vin(vin)
        elif demo:
            self.vehicle.vin = vin  # demo profile already set year/engine/model
        else:
            self.vehicle.vin = None
        self.vehicle.connected = True
        self.vehicle.ecu_says_diesel = obd.diesel
        self.vehicle.check_consistency()
        if obd.t.port != "DEMO":
            self.cfg.update(port=obd.t.port, baud=obd.t.baud)
            self.save_cfg()
        nsup = len([p for p in obd.supported if p in PIDS])
        self.set_conn_ui("on", "Connected", f"{obd.t.name} · {obd.elm_version} · {obd.protocol} · "
                                            f"{nsup} live sensors · {'fast' if obd.multi_pid else 'standard'} polling")
        self.refresh_vehicle()
        if vin:
            self.toast.show(f"Connected to {self.vehicle.title}", OK)
        else:
            self.toast.show("Connected. This vehicle doesn't report its VIN, so check the year, model and engine "
                            "in the Vehicle card.", BLUE, 7000)
        self.start_live()
        self.read_codes(quiet=True)

    def disconnect(self):
        self.stop_live()
        obd, self.obd = self.obd, None
        if obd:
            self.executor.submit(obd.close)
        self.set_conn_ui("off", "Not connected", "Disconnected.")
        self.vehicle.connected = False
        self.vehicle.ecu_says_diesel = None  # forget what the last engine computer reported
        self.vehicle.check_consistency()
        self.top_vehicle.config(text="")
        for g in self.gauges.values():
            g.clear()

    def reconnect(self):
        """Connection dropped mid-stream: try to get it back without bothering the user."""
        old = self.obd
        self.stop_live()
        self.obd = None
        if old:
            self.executor.submit(old.close)
        port, baud = getattr(old.t, "port", None), getattr(old.t, "baud", None)
        self.toast.show("Connection lost, reconnecting...", ORANGE)

        demo_profile = self.demo_var.get()

        def make():
            if port == "DEMO":
                return SimulatedTransport(demo_profile)
            last = None
            for _ in range(3):
                try:
                    return SerialTransport(port, baud) if port and port != "DEMO" else auto_detect(None, self.log)
                except OBDError as e:
                    last = e
                    time.sleep(2)
            raise last
        self._connect_with(make, on_fail=lambda e: self.toast.show("Couldn't reconnect. Check the adapter, then "
                                                                   "click Auto Connect.", BAD, 6000))

    # ================================================================== live data
    def toggle_live(self):
        if self.live_running:
            self.stop_live()
        elif self.need_conn():
            self.start_live()

    def start_live(self):
        if not self.obd or self.live_running:
            return
        self.live_pids = sorted(p for p in self.obd.supported if p in PIDS)
        self.live_tree.delete(*self.live_tree.get_children())
        for p in self.live_pids:
            self.live_tree.insert("", "end", iid=str(p), values=(PIDS[p][0], "-", "", "", ""))
        if 0x0B in self.obd.supported and self.vehicle.kind == "diesel":
            self.live_tree.insert("", "end", iid="boost", values=("Boost (calculated)", "-", "", "", ""))
        self.live_tree.insert("", "end", iid="batt", values=("Battery (at OBD port)", "-", "V", "", ""))
        self.live_running = True
        self._cycle_n = 0
        for b in (self.btn_live_dash, self.btn_live):
            b.config(text="Stop live")
        self._live_cycle()

    def stop_live(self):
        self.live_running = False
        for b in (self.btn_live_dash, self.btn_live):
            b.config(text="Start live")
        self.stop_record()

    def _live_cycle(self):
        if not self.live_running or not self.obd:
            return
        obd, pids = self.obd, list(self.live_pids)
        self._cycle_n += 1
        want_batt = self._cycle_n % 4 == 1

        def work():
            t0 = time.time()
            vals = obd.read_pids(pids)
            if want_batt:
                vals["batt"] = obd.battery_voltage()
            return vals, time.time() - t0

        def done(res):
            if not self.live_running or obd is not self.obd:
                return
            vals, dt = res
            if vals.get(0x0B) is not None and self.vehicle.kind == "diesel":
                vals["boost"] = max(0, vals[0x0B] - (vals.get(0x33) or 101))
            now = time.time()
            if vals.get("batt"):
                self.voltage = vals["batt"]
            for key, val in vals.items():
                self.history.setdefault(key, deque(maxlen=300)).append((now, val))
                if val is None or not self.live_tree.exists(str(key)):
                    continue
                lo, hi = self.live_minmax.get(key, (val, val))
                lo, hi = min(lo, val), max(hi, val)
                self.live_minmax[key] = (lo, hi)
                v, u = self.fmt(key, val)
                self.live_tree.item(str(key), values=(self.live_tree.item(str(key), "values")[0], v, u,
                                                      self.fmt(key, lo)[0], self.fmt(key, hi)[0]))
            self.update_gauges(vals)
            self.live_rate.config(text=f"{1 / dt:.1f} updates/s" if dt > 0 else "")
            if self.current_page == "live":
                self.draw_spark()
            elif self.current_page == "dashboard" and self._cycle_n % 2 == 0:
                for sp, key in zip(self.trends, (0x0C, 0x05)):
                    hist = list(self.history.get(key, []))[-200:]
                    name = "Engine RPM - trend" if key == 0x0C else ("Boost - trend" if key == "boost" else "Coolant - trend")
                    sp.draw([self.conv(key, v)[0] if v is not None else None for _, v in hist], name, self.fmt(key, 1)[1])
            if self.csv_writer:
                self.csv_writer.writerow([datetime.datetime.now().isoformat(timespec="milliseconds")] +
                                         [None if vals.get(p) is None else round(vals[p], 3) for p in pids])
            self.after(15, self._live_cycle)

        def failed(err):
            if obd is not self.obd:
                return
            if self.var_reconnect.get():
                self.reconnect()
            else:
                self.stop_live()
                self.toast.show(f"Live data stopped: {err}", BAD, 6000)
        self.run_bg(work, done, on_err=failed)

    def _page_live(self, p):
        c = card(p, "All sensors")
        c.pack(fill="both", expand=True)
        self.btn_live = FlatButton(c.header, "Start live", self.toggle_live, kind="secondary", small=True)
        self.btn_live.pack(side="right")
        self.btn_rec = FlatButton(c.header, "● Record CSV", self.toggle_record, kind="ghost", small=True)
        self.btn_rec.pack(side="right", padx=6)
        FlatButton(c.header, "Reset min/max", self.live_minmax.clear, kind="ghost", small=True).pack(side="right")
        self.live_rate = label(c.header, "", 9, MUTED)
        self.live_rate.pack(side="right", padx=10)
        fr, self.live_tree = scrolled(c.body, lambda m: ttk.Treeview(m, columns=("n", "v", "u", "lo", "hi"), show="headings"))
        for col, w, t in (("n", 340, "Parameter"), ("v", 120, "Value"), ("u", 70, "Unit"), ("lo", 110, "Min"), ("hi", 110, "Max")):
            self.live_tree.heading(col, text=t)
            self.live_tree.column(col, width=px(w), anchor="w" if col in ("n", "u") else "e")
        fr.pack(fill="both", expand=True)
        self.live_tree.bind("<<TreeviewSelect>>", self.on_live_select)
        self.spark = Sparkline(c.body, 150)
        self.spark.pack(fill="x", pady=(10, 0))
        label(c.body, "Healthy warm engine: fuel trims (short + long) within +/-10%, coolant about 195-220 F, "
                      "charging 13.5-14.7 V. Click a row to chart it.", 9, MUTED).pack(fill="x", pady=(6, 0))

    def on_live_select(self, _e=None):
        sel = self.live_tree.selection()
        if sel:
            self.selected_live = sel[0]
            self.draw_spark()

    def draw_spark(self):
        key = self.selected_live
        if key is None:
            return
        k = int(key) if key.isdigit() else key
        vals = [self.conv(k, v)[0] if v is not None else None for _, v in list(self.history.get(k, []))[-150:]]
        name = PIDS[k][0] if k in PIDS else self.live_tree.item(key, "values")[0]
        self.spark.draw(vals, name, self.fmt(k, 1)[1])

    def toggle_record(self):
        if self.csv_writer:
            self.stop_record()
            return
        if not self.live_running:
            self.toast.show("Start live data first.", ORANGE)
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                            initialfile=f"ram_log_{datetime.datetime.now():%Y%m%d_%H%M}.csv")
        if not path:
            return
        self.csv_file = open(path, "w", newline="")
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow(["time"] + [f"{PIDS[p][0]} ({PIDS[p][1]})" for p in self.live_pids])
        self.btn_rec.config(text="■ Stop recording", fg=ACCENT)
        self.toast.show(f"Recording to {os.path.basename(path)}", BLUE)

    def stop_record(self):
        if self.csv_file:
            self.csv_file.close()
            self.toast.show("Recording saved.", OK)
        self.csv_file = self.csv_writer = None
        if hasattr(self, "btn_rec"):
            self.btn_rec.config(text="● Record CSV", fg=TEXT)

    # ================================================================== codes
    def _page_codes(self, p):
        top = tk.Frame(p, bg=BG)
        top.pack(fill="x", pady=(0, 12))
        self.mil_chip = tk.Label(top, text="Check-engine light: ?", bg=CARD2, fg=TEXT, font=(FS, 10), padx=12, pady=6)
        self.mil_chip.pack(side="left")
        self.count_chip = tk.Label(top, text="No scan yet", bg=CARD2, fg=MUTED, font=(F, 10), padx=12, pady=6)
        self.count_chip.pack(side="left", padx=8)
        FlatButton(top, "Clear codes...", self.clear_codes, kind="secondary").pack(side="right")
        look = tk.Frame(top, bg=BG)
        look.pack(side="left", padx=(16, 0))
        label(look, "Look up a code", 9, MUTED, bg=BG).pack(side="left")
        self.lookup_var = tk.StringVar()
        ent = ttk.Entry(look, textvariable=self.lookup_var, width=9)
        ent.pack(side="left", padx=6)
        ent.bind("<Return>", lambda _e: self.lookup_code())
        FlatButton(look, "Go", self.lookup_code, kind="secondary", small=True).pack(side="left")
        FlatButton(top, "Freeze frame", self.read_freeze, kind="secondary").pack(side="right", padx=8)
        FlatButton(top, "Read all codes", self.read_codes).pack(side="right")

        body = tk.Frame(p, bg=BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=5, uniform="c")
        body.columnconfigure(1, weight=4, uniform="c")
        body.rowconfigure(0, weight=1)
        lc = card(body, "Codes")
        lc.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        fr, self.codes_tree = scrolled(lc.body, lambda m: ttk.Treeview(m, columns=("c", "s", "m", "v", "d"), show="headings"))
        for col, w, t in (("c", 58, "Code"), ("s", 76, "Status"), ("m", 92, "Module"), ("v", 66, "Severity"), ("d", 150, "Description")):
            self.codes_tree.heading(col, text=t, anchor="w")
            self.codes_tree.column(col, width=px(w), anchor="w", stretch=col == "d")
        for s, col in SEV_COLOR.items():
            self.codes_tree.tag_configure(f"s{s}", foreground=col)
        fr.pack(fill="both", expand=True)
        self.codes_tree.bind("<<TreeviewSelect>>", self.show_code_detail)
        rc = card(body, "Details")
        rc.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        FlatButton(rc.header, "Owner's manual", self.open_manual, kind="secondary", small=True).pack(side="right")
        fr2, self.code_detail = scrolled(rc.body, lambda m: dark_text(m))
        fr2.pack(fill="both", expand=True)
        self.code_detail.tag_configure("h", font=(FS, 12))
        self.code_detail.tag_configure("m", foreground=MUTED)
        self._detail_placeholder()

    def _detail_placeholder(self):
        self.code_detail.delete("1.0", "end")
        self.code_detail.insert("end", "Select a code to see likely causes for your engine.\n\n", "m")
        self.code_detail.insert("end", "Stored: confirmed fault. Pending: seen once, not confirmed yet. Permanent (2010 and newer): "
                                       "clears itself after the computer confirms the repair over several drives.\n\n", "m")
        self.code_detail.insert("end", "No adapter, or a 1994-1995 vehicle?\n", "h")
        self.code_detail.insert("end", "Without starting the engine, turn the key ON-OFF-ON-OFF-ON (ending ON) within "
                                       "about 5 seconds. On most 1994-1995 models the check-engine light flashes two-digit "
                                       "codes (for example 4 flashes, pause, 2 flashes = 42); 55 means the end. Many "
                                       "newer vehicles show P-codes in the odometer instead. Type any code into "
                                       "'Look up a code' above.", "m")

    def _dtc_work(self, obd):
        out = []
        for mode, status in (("03", "Stored"), ("07", "Pending"), ("0A", "Permanent")):
            try:
                out += [(c, status, m) for c, m in obd.read_dtcs(mode)]
            except OBDError as e:
                self.log(f"Mode {mode} failed: {e}")
        return out, obd.monitor_status()

    def read_codes(self, quiet=False):
        if not self.obd:
            if not quiet:
                self.need_conn()
            return
        obd = self.obd

        def done(res):
            self.dtcs, self.monitors = res
            self.fill_codes()
            if not quiet:
                self.toast.show(f"Found {len(self.dtcs)} code(s)." if self.dtcs else "No trouble codes.",
                                ORANGE if self.dtcs else OK)
        self.run_bg(lambda: self._dtc_work(obd), done, quiet=quiet)

    def fill_codes(self):
        fam = self.vehicle.family
        self.codes_tree.delete(*self.codes_tree.get_children())
        for i, (code, status, module) in enumerate(self.dtcs):
            desc, sev, _, _ = kb.describe_dtc(code, fam, self.vehicle.classic)
            self.codes_tree.insert("", "end", iid=str(i), values=(code, status, module, SEV_TEXT[sev], desc), tags=(f"s{sev}",))
        mil = bool(self.monitors and self.monitors.get("mil"))
        self.mil_chip.config(text=f"Check-engine light: {'ON' if mil else 'off'}", bg=BAD if mil else CARD2)
        n = len(self.dtcs)
        self.count_chip.config(text=f"{n} code(s)" if n else "No codes", fg=ORANGE if n else OK)
        self.set_badge("codes", str(n) if n else "", BAD if mil else ORANGE)
        self._detail_placeholder()

    def show_code_detail(self, _e=None):
        sel = self.codes_tree.selection()
        if not sel:
            return
        code, status, module = self.dtcs[int(sel[0])]
        desc, sev, advice, _ = kb.describe_dtc(code, self.vehicle.family, self.vehicle.classic)
        t = self.code_detail
        t.delete("1.0", "end")
        t.tag_configure("sev", foreground=SEV_COLOR[sev], font=(FS, 10))
        t.insert("end", f"{code}  {desc}\n", "h")
        t.insert("end", f"{SEV_TEXT[sev]}", "sev")
        t.insert("end", f"  ·  {status}  ·  {module}\n\n", "m")
        t.insert("end", "Likely causes / what to check\n", "h")
        t.insert("end", advice + "\n\n")
        steps = kb.manual_steps(code, self.vehicle.family, self.vehicle.classic)
        if steps:
            t.insert("end", f"Service-manual style steps for your {self.vehicle.engine_label}\n", "h")
            for i, s in enumerate(steps, 1):
                t.insert("end", f"{i}.  {s}\n")
            t.insert("end", "\nConfirm specs and procedures in the factory service manual for your exact vehicle. "
                            "Use 'Owner's manual' above to find yours.", "m")

    def lookup_code(self):
        res = kb.lookup_code(self.lookup_var.get(), self.vehicle.family, self.vehicle.classic)
        t = self.code_detail
        t.delete("1.0", "end")
        if not res:
            t.insert("end", "Type a two-digit flash code (like 42) or a P-code (like P0301).", "m")
            return
        title, body = res
        t.insert("end", title + "\n", "h")
        t.insert("end", body + "\n")
        t.insert("end", "\nConfirm specs and procedures in the factory service manual for your exact vehicle.", "m")

    def open_manual(self):
        v = self.vehicle
        q = f"{v.title} owner's manual"
        webbrowser.open("https://www.google.com/search?q=" + quote_plus(q))
        self.toast.show("Opened a web search for your vehicle's owner's manual.", BLUE)

    def read_freeze(self):
        if not self.need_conn():
            return

        def done(frame):
            t = self.code_detail
            t.delete("1.0", "end")
            if not frame:
                t.insert("end", "No freeze frame stored (normal when there are no stored codes).", "m")
                return
            t.insert("end", f"Freeze frame\n", "h")
            t.insert("end", f"Conditions when {frame.get('Trigger DTC', '?')} was set:\n\n", "m")
            for pid, val in frame.items():
                if pid != "Trigger DTC":
                    v, u = self.fmt(pid, val)
                    t.insert("end", f"{PIDS[pid][0]:<30}{v} {u}\n")
        self.run_bg(self.obd.read_freeze_frame, done)

    def clear_codes(self):
        if not self.need_conn():
            return
        if not messagebox.askyesno(APP, "Clear all trouble codes and turn off the check-engine light?\n\n"
                                        "• Key ON, engine OFF.\n"
                                        "• Freeze frames and emissions readiness monitors will be erased. The vehicle "
                                        "may fail inspection until they complete (a few days of driving).\n"
                                        "• Clearing doesn't fix anything. The code comes back if the fault is still there.\n\n"
                                        "Continue?", icon="warning"):
            return

        def done(ok):
            if ok:
                self.toast.show("Codes cleared.", OK)
            elif (self.vehicle.year or 0) >= 2018:
                messagebox.showinfo(APP, "The vehicle didn't clear the codes.\n\nMany 2018 and newer vehicles have a "
                                         "Secure Gateway that blocks clearing codes from generic adapters. Reading "
                                         "codes and live data still works. After a repair the check-engine light "
                                         "turns off by itself, or a shop with an authorized scan tool can clear it.")
            else:
                self.toast.show("The vehicle didn't confirm. Try with key ON, engine OFF.", BAD)
            self.read_codes(quiet=True)
        self.run_bg(self.obd.clear_dtcs, done)

    # ================================================================== health
    def _page_health(self, p):
        top = card(p)
        top.pack(fill="x", pady=(0, 12))
        row = tk.Frame(top.body, bg=CARD)
        row.pack(fill="x")
        self.score_gauge = Gauge(row, "Health score", "/ 100", 0, 100, [(0, 50, BAD), (50, 75, ORANGE), (75, 90, WARN), (90, 101, OK)], size=150)
        self.score_gauge.pack(side="left")
        mid = tk.Frame(row, bg=CARD)
        mid.pack(side="left", fill="both", expand=True, padx=16)
        self.health_head = label(mid, "Run a full health scan", 14, bold=True)
        self.health_head.pack(fill="x", pady=(18, 4))
        self.health_sub = label(mid, "Best with the engine warmed up and idling. It takes about 20-40 seconds and checks "
                                     "codes, readiness, fuel trims, idle, cooling and charging.", 10, MUTED, wraplength=640)
        self.health_sub.pack(fill="x")
        self.scan_bar = ttk.Progressbar(mid, mode="determinate", maximum=100)
        self.scan_bar.pack(fill="x", pady=(14, 4))
        self.scan_status = label(mid, "", 9, MUTED)
        self.scan_status.pack(fill="x")
        btns = tk.Frame(row, bg=CARD)
        btns.pack(side="right", padx=6)
        FlatButton(btns, "Run health scan", self.run_scan).pack(fill="x", pady=(30, 8))
        FlatButton(btns, "Save report...", self.save_report, kind="secondary").pack(fill="x")

        rc = card(p, "Findings")
        rc.pack(fill="both", expand=True)
        fr, self.report = scrolled(rc.body, lambda m: dark_text(m))
        fr.pack(fill="both", expand=True)
        self.report.tag_configure("h", font=(FS, 11))
        self.report.tag_configure("m", foreground=MUTED)
        for s, col in SEV_COLOR.items():
            self.report.tag_configure(f"s{s}", foreground=col, font=(FS, 10))

    def run_scan(self):
        if not self.need_conn():
            return
        was_live = self.live_running
        self.stop_live()
        obd = self.obd
        self.scan_bar["value"] = 0

        def work():
            self.progress("Reading trouble codes...", 0.05)
            dtcs, mon = self._dtc_work(obd)
            self.progress("Checking battery and charging...", 0.15)
            volts = obd.battery_voltage()
            pids = [p for p in SCAN_PIDS if p in obd.supported]
            samples = {}
            for i in range(20):
                self.progress(f"Sampling engine data ({i + 1}/20)...", 0.15 + 0.85 * (i + 1) / 20)
                now = time.time()
                for p, v in obd.read_pids(pids).items():
                    samples.setdefault(p, []).append((now, v))
            return dtcs, mon, volts, samples

        def done(res):
            self.dtcs, self.monitors, volts, samples = res
            self.voltage = volts or self.voltage
            self.findings = kb.analyze(self.dtcs, samples, self.voltage, self.monitors, self.vehicle)
            self.fill_codes()
            self.render_report()
            self.refresh_maint()
            self.progress(f"Scan finished at {datetime.datetime.now():%H:%M:%S}.", 1)
            if was_live and self.obd:
                self.start_live()
        self.run_bg(work, done)

    def render_report(self):
        r = self.report
        r.delete("1.0", "end")
        score = kb.health_score(self.findings)
        self.score_gauge.set(score)
        urgent = sum(f.severity == 3 for f in self.findings)
        soon = sum(f.severity == 2 for f in self.findings)
        if urgent:
            head, col = f"{urgent} urgent issue(s): read before driving far", BAD
        elif soon:
            head, col = f"{soon} issue(s) to fix soon", ORANGE
        else:
            head, col = "No serious problems detected", OK
        self.health_head.config(text=head, fg=col)
        self.health_sub.config(text=f"{self.vehicle.title} · VIN {self.vehicle.vin or '?'} · "
                                    f"{datetime.datetime.now():%Y-%m-%d %H:%M}")
        self.set_badge("health", str(urgent + soon) if urgent + soon else "", BAD if urgent else ORANGE)
        for f in self.findings:
            r.insert("end", f"  {SEV_TEXT[f.severity].upper()}  ", f"s{f.severity}")
            r.insert("end", f.title + "\n", "h")
            r.insert("end", f.detail + "\n")
            for a in f.actions:
                r.insert("end", f"   •  {a}\n")
            r.insert("end", "\n")
        r.insert("end", "Upgrade and maintenance ideas based on this scan are on the Maintenance & Upgrades page.\n"
                        "This tool reads generic OBD-II data. Confirm a diagnosis with testing before replacing parts.", "m")

    def save_report(self):
        text = self.report.get("1.0", "end").strip()
        if not text:
            self.toast.show("Run a health scan first.", ORANGE)
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")],
                                            initialfile=f"ram_health_{datetime.datetime.now():%Y%m%d_%H%M}.txt")
        if not path:
            return
        lines = [f"{APP} - Health report", self.vehicle.title, f"VIN {self.vehicle.vin}",
                 f"Score {kb.health_score(self.findings)}/100", "", text, "", "MAINTENANCE", "-" * 60]
        lines += [" | ".join(self.maint_tree.item(i, "values")) for i in self.maint_tree.get_children()]
        lines += ["", "UPGRADES", "-" * 60]
        lines += [f"[{lb}] {cat}: {name} ({cost})\n    {why}" for _, lb, cat, name, cost, why in kb.upgrade_suggestions(self.vehicle, self.findings)]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        self.toast.show(f"Saved {os.path.basename(path)}", OK)

    # ================================================================== maintenance & upgrades
    def _page_maint(self, p):
        top = tk.Frame(p, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        label(top, "Odometer (miles)", 10, MUTED).pack(side="left")
        self.miles_var = tk.StringVar(value=str(self.cfg.get("mileage", 120000)))
        e = ttk.Entry(top, textvariable=self.miles_var, width=10)
        e.pack(side="left", padx=8)
        e.bind("<Return>", lambda _e: self.refresh_maint())
        FlatButton(top, "Update", self.refresh_maint, kind="secondary", small=True).pack(side="left")
        label(top, "  Generic OBD-II can't read the odometer on these vehicles, so type it in.", 9, MUTED).pack(side="left")

        m = card(p, "Maintenance schedule")
        m.pack(fill="both", expand=True, pady=(0, 10))
        fr, self.maint_tree = scrolled(m.body, lambda w: ttk.Treeview(w, columns=("s", "i", "w", "n"), show="headings", height=7))
        for col, w, t in (("s", 110, "Status"), ("i", 230, "Item"), ("w", 300, "Interval"), ("n", 200, "Notes")):
            self.maint_tree.heading(col, text=t, anchor="w")
            self.maint_tree.column(col, width=px(w), anchor="w", stretch=col == "n")
        self.maint_tree.tag_configure("DUE SOON", foreground=ORANGE)
        self.maint_tree.tag_configure("CHECK RECORDS", foreground=WARN)
        self.maint_tree.tag_configure("SPEC", foreground=BLUE)
        fr.pack(fill="both", expand=True)
        self.maint_detail = label(m.body, "Select a row to see the full interval and notes.", 10, MUTED, wraplength=1000)
        self.maint_detail.pack(fill="x", pady=(8, 0))
        self.maint_tree.bind("<<TreeviewSelect>>", lambda e: self.maint_tree.selection() and self.maint_detail.config(
            fg=TEXT, text=" — ".join(x for x in self.maint_tree.item(self.maint_tree.selection()[0], "values")[1:] if x)))

        u = card(p, "Upgrades & suggestions (run a health scan to personalise)")
        u.pack(fill="both", expand=True)
        fr, self.up_tree = scrolled(u.body, lambda w: ttk.Treeview(w, columns=("p", "c", "n", "$"), show="headings", height=7))
        for col, w, t in (("p", 130, "Priority"), ("c", 110, "Category"), ("n", 300, "Upgrade"), ("$", 150, "Est. cost")):
            self.up_tree.heading(col, text=t, anchor="w")
            self.up_tree.column(col, width=px(w), anchor="w", stretch=col == "n")
        self.up_tree.tag_configure("p2", foreground=BAD)
        self.up_tree.tag_configure("p1", foreground=ORANGE)
        fr.pack(fill="both", expand=True)
        self.up_tree.bind("<<TreeviewSelect>>", self.show_upgrade)
        self.up_detail = label(u.body, "Select an upgrade to see why it's suggested.", 10, MUTED, wraplength=1000)
        self.up_detail.pack(fill="x", pady=(8, 0))

    def refresh_maint(self):
        try:
            miles = int(self.miles_var.get().replace(",", "").strip())
        except ValueError:
            self.toast.show("Enter the odometer as a number, e.g. 118500", BAD)
            return
        if miles != self.cfg.get("mileage"):
            self.cfg["mileage"] = miles
            self.save_cfg()
        self.maint_tree.delete(*self.maint_tree.get_children())
        order = {"SPEC": -1, "DUE SOON": 0, "CHECK RECORDS": 1, "OK": 2}
        for row in sorted(kb.maintenance_report(miles, self.vehicle), key=lambda r: order[r[0]]):
            self.maint_tree.insert("", "end", values=row, tags=(row[0],))
        self.up_tree.delete(*self.up_tree.get_children())
        self._up_rows = kb.upgrade_suggestions(self.vehicle, self.findings)
        for i, (_, lb, cat, name, cost, _) in enumerate(self._up_rows):
            self.up_tree.insert("", "end", iid=str(i), values=(lb, cat, name, cost),
                                tags=({"Recommended now": "p2", "Recommended": "p1"}.get(lb, "p0"),))

    def show_upgrade(self, _e=None):
        sel = self.up_tree.selection()
        if sel:
            r = self._up_rows[int(sel[0])]
            self.up_detail.config(text=f"{r[3]} ({r[4]}): {r[5]}", fg=TEXT)

    # ================================================================== vehicle settings
    def _page_settings(self, p):
        p.columnconfigure(0, weight=3)
        p.columnconfigure(1, weight=2)
        p.rowconfigure(1, weight=1)
        ban = tk.Frame(p, bg="#1d2a3a", highlightthickness=1, highlightbackground="#2b4664")
        ban.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        label(ban, "About these service and settings items", 10, BLUE, bold=True, bg="#1d2a3a").pack(anchor="w", padx=14, pady=(10, 2))
        label(ban, "This app only reads data. It doesn't write any settings. The items below are service work or settings "
                   "changes done with hand tools, the service manual, or a scan tool like AlfaOBD or JScan. Those tools "
                   "handle module security, back up the original values and only show options your vehicle supports. "
                   "Tick the ones you want and export a checklist to take to your garage or follow yourself.",
              9, TEXT, bg="#1d2a3a", wraplength=1000).pack(anchor="w", padx=14, pady=(0, 10))

        tw = card(p, "Service & settings checklist for your vehicle")
        tw.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        FlatButton(tw.header, "Export checklist...", self.export_tweaks, kind="secondary", small=True).pack(side="right")
        fr, self.tweak_tree = scrolled(tw.body, lambda w: ttk.Treeview(w, columns=("x", "n", "m", "t", "r"), show="headings"))
        for col, w, t in (("x", 26, ""), ("n", 250, "Change"), ("m", 100, "Module"), ("t", 125, "Tool"), ("r", 62, "Risk")):
            self.tweak_tree.heading(col, text=t, anchor="w")
            self.tweak_tree.column(col, width=px(w), anchor="center" if col == "x" else "w", stretch=col == "n")
        self.tweak_tree.tag_configure("on", foreground=OK)
        fr.pack(fill="both", expand=True)
        self.tweak_tree.bind("<ButtonRelease-1>", self.on_tweak_click)
        self.tweak_detail = label(tw.body, "Click a row to tick it and see notes.", 9, MUTED, wraplength=620)
        self.tweak_detail.pack(fill="x", pady=(8, 0))

        right = tk.Frame(p, bg=BG)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        mi = card(right, "Module & software info (read-only)")
        mi.pack(fill="both", expand=True, pady=(0, 10))
        FlatButton(mi.header, "Read", self.read_modules, kind="secondary", small=True).pack(side="right")
        fr, self.mod_tree = scrolled(mi.body, lambda w: ttk.Treeview(w, columns=("m", "k", "v"), show="headings", height=6))
        for col, w, t in (("m", 125, "Module"), ("k", 85, "Item"), ("v", 120, "Value")):
            self.mod_tree.heading(col, text=t, anchor="w")
            self.mod_tree.column(col, width=px(w), anchor="w", stretch=col == "v")
        fr.pack(fill="both", expand=True)
        label(mi.body, "Give the calibration IDs to a dealer to check for software updates. Vehicles before about "
                       "2005 usually don't report this, so a blank list is normal for them.", 9, MUTED, wraplength=400).pack(fill="x", pady=(6, 0))

        pr = card(right, "App preferences")
        pr.pack(fill="x")
        for text, var in (("Auto-connect when the app starts", self.var_auto),
                          ("Reconnect automatically if the adapter drops", self.var_reconnect),
                          ("US units (F, mph, psi)", self.units_us)):
            ttk.Checkbutton(pr.body, text=text, variable=var, command=self.on_units).pack(anchor="w", pady=2)
        btns = tk.Frame(pr.body, bg=CARD)
        btns.pack(anchor="w", pady=(6, 0))
        FlatButton(btns, "Forget saved adapter", self.forget_adapter, kind="ghost", small=True).pack(side="left")
        FlatButton(btns, "About & licenses", self.show_about, kind="ghost", small=True).pack(side="left", padx=(8, 0))

    def refresh_tweaks(self):
        self._tweaks = kb.tweaks_for(self.vehicle)
        self.tweak_tree.delete(*self.tweak_tree.get_children())
        for i, (name, mod, tool, risk, notes, _) in enumerate(self._tweaks):
            on = name in self.tweak_checked
            self.tweak_tree.insert("", "end", iid=str(i), values=("✔" if on else "□", name, mod, tool, risk),
                                   tags=("on",) if on else ())

    def on_tweak_click(self, e):
        iid = self.tweak_tree.identify_row(e.y)
        if not iid:
            return
        name, mod, tool, risk, notes, _ = self._tweaks[int(iid)]
        if name in self.tweak_checked:
            self.tweak_checked.discard(name)
        else:
            self.tweak_checked.add(name)
        on = name in self.tweak_checked
        self.tweak_tree.item(iid, values=("✔" if on else "□", name, mod, tool, risk), tags=("on",) if on else ())
        self.tweak_detail.config(text=f"{name}: {notes}", fg=TEXT)

    def export_tweaks(self):
        chosen = [t for t in self._tweaks if t[0] in self.tweak_checked]
        if not chosen:
            self.toast.show("Tick at least one change first.", ORANGE)
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")],
                                            initialfile="ram_settings_checklist.txt")
        if not path:
            return
        lines = [f"Settings checklist - {self.vehicle.title} - VIN {self.vehicle.vin or '?'}", "",
                 "Before you start: battery charger connected (or engine running), note or back up every original value.", ""]
        for name, mod, tool, risk, notes, _ in chosen:
            lines += [f"[ ] {name}", f"    Module: {mod}   Tool: {tool}   Risk: {risk}", f"    {notes}", ""]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        self.toast.show(f"Saved {os.path.basename(path)}", OK)

    def read_modules(self):
        if not self.need_conn():
            return

        def done(mods):
            self.mod_tree.delete(*self.mod_tree.get_children())
            if self.vehicle.vin:
                self.mod_tree.insert("", "end", values=("Vehicle", "VIN", self.vehicle.vin))
            for m, items in mods.items():
                for k, v in items.items():
                    self.mod_tree.insert("", "end", values=(m, k, v))
            if not mods:
                self.toast.show("The modules didn't report calibration info (common on older vehicles).", ORANGE)
        self.run_bg(self.obd.read_module_info, done)

    def forget_adapter(self):
        self.cfg.update(port=None, baud=38400)
        self.save_cfg()
        self.toast.show("Saved adapter forgotten. Auto Connect will scan every port.", BLUE)

    # ================================================================== privacy
    def _page_privacy(self, p):
        self.priv_card = tk.Frame(p, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        self.priv_card.pack(fill="x", pady=(0, 12))
        row = tk.Frame(self.priv_card, bg=CARD)
        row.pack(fill="x", padx=16, pady=14)
        self.priv_dot = Dot(row, OK, bg=CARD)
        self.priv_dot.pack(side="left", anchor="n", pady=6)
        btns = tk.Frame(row, bg=CARD)
        btns.pack(side="right", padx=(10, 0))
        col = tk.Frame(row, bg=CARD)
        col.pack(side="left", fill="x", expand=True, padx=10)
        self.priv_head = label(col, "", 13, bold=True)
        self.priv_head.pack(fill="x")
        self.priv_text = label(col, "", 10, MUTED, wraplength=760)
        self.priv_text.pack(fill="x", pady=(4, 0))
        FlatButton(btns, "Export checklist...", self.save_privacy, kind="secondary", small=True).pack(fill="x")

        c = card(p, "Your connected services and data")
        c.pack(fill="both", expand=True)
        fr, self.priv_steps = scrolled(c.body, lambda m: dark_text(m))
        fr.pack(fill="both", expand=True)
        self.priv_steps.tag_configure("sec", font=(FS, 12), foreground=TEXT, spacing1=6, spacing3=4)
        self.priv_steps.tag_configure("h", font=(FS, 10), foreground=BLUE, spacing1=8)
        self.priv_steps.tag_configure("m", foreground=MUTED)
        self.refresh_privacy()

    def refresh_privacy(self):
        if not hasattr(self, "priv_head"):
            return
        lvl, head, text = vh.telematics_status(self.vehicle.year, self.vehicle.model)
        self.priv_dot.set({0: OK, 1: WARN, 2: ORANGE}[lvl])
        self.priv_head.config(text=f"{self.vehicle.title}: {head}")
        self.priv_text.config(text=text)
        t = self.priv_steps
        t.config(state="normal")
        t.delete("1.0", "end")
        t.insert("end", "Manage connected services\n", "sec")
        steps_manage, steps_view = vh.privacy_steps(self.vehicle.year)
        for h, body in steps_manage:
            t.insert("end", h + "\n", "h")
            t.insert("end", body + "\n")
        t.insert("end", "\nYour data rights\n", "sec")
        for h, body in steps_view:
            t.insert("end", h + "\n", "h")
            t.insert("end", body + "\n")
        t.insert("end", "\nGeneral information only, not legal advice. This app never sends data anywhere; "
                        "everything stays on this PC.", "m")
        t.config(state="disabled")

    def save_privacy(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")],
                                            initialfile="ram_privacy_checklist.txt")
        if not path:
            return
        lvl, head, text = vh.telematics_status(self.vehicle.year, self.vehicle.model)
        lines = [f"Privacy checklist - {self.vehicle.title}", "", head, text, "", "MANAGE CONNECTED SERVICES"]
        steps_manage, steps_view = vh.privacy_steps(self.vehicle.year)
        lines += [f"[ ] {h}\n    {b}" for h, b in steps_manage]
        lines += ["", "YOUR DATA RIGHTS"] + [f"[ ] {h}\n    {b}" for h, b in steps_view]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        self.toast.show(f"Saved {os.path.basename(path)}", OK)

    # ================================================================== log
    def _page_log(self, p):
        c = card(p, "Adapter communication")
        c.pack(fill="both", expand=True)
        FlatButton(c.header, "Clear", lambda: self.log_text.delete("1.0", "end"), kind="ghost", small=True).pack(side="right")
        fr, self.log_text = scrolled(c.body, lambda m: dark_text(m))
        self.log_text.config(font=("Consolas", 9))
        fr.pack(fill="both", expand=True)

    # ==================================================================
    def on_close(self):
        self.save_cfg()
        self.stop_live()
        if self.obd:
            try:
                self.obd.close()
            except Exception:
                pass
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.destroy()


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on high-DPI screens
    except Exception:
        pass
    App().mainloop()
