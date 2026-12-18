"""Dark theme + custom widgets (animated gauges, bars, sparkline, flat buttons, toasts) for Tk."""
import math
import tkinter as tk
from tkinter import ttk

BG = "#0e1116"
SIDEBAR = "#12161c"
CARD = "#181d25"
CARD2 = "#202632"
BORDER = "#2a3240"
TEXT = "#e8eaed"
MUTED = "#8f99a6"
ACCENT = "#e53935"
ACCENT_H = "#ff5a52"
BLUE = "#42a5f5"
OK = "#43a047"
WARN = "#fbc02d"
ORANGE = "#fb8c00"
BAD = "#e53935"
SEV_COLOR = {3: BAD, 2: ORANGE, 1: WARN, 0: OK}

S = 1.0  # display scale factor, set by init_scaling()


def px(n):
    return int(round(n * S))


def init_scaling(root):
    global S
    S = max(1.0, root.winfo_fpixels("1i") / 96.0)
    return S


F = "Segoe UI"
FS = "Segoe UI Semibold"


def apply_theme(root):
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, fieldbackground=CARD2, bordercolor=BORDER,
                lightcolor=CARD2, darkcolor=CARD2, troughcolor=CARD, font=(F, 10))
    s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, rowheight=px(28),
                borderwidth=0, font=(F, 10))
    s.map("Treeview", background=[("selected", "#2d3a4f")], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background=CARD2, foreground=MUTED, relief="flat", font=(FS, 9), padding=6)
    s.map("Treeview.Heading", background=[("active", BORDER)])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    s.configure("Vertical.TScrollbar", background="#323b4a", troughcolor=CARD, arrowcolor=MUTED, borderwidth=0,
                bordercolor=CARD, lightcolor="#323b4a", darkcolor="#323b4a", gripcount=0, arrowsize=px(12))
    s.map("Vertical.TScrollbar", background=[("active", "#3f4a5c")], lightcolor=[("active", "#3f4a5c")],
          darkcolor=[("active", "#3f4a5c")])
    s.configure("TCombobox", fieldbackground=CARD2, background=CARD2, foreground=TEXT, arrowcolor=TEXT,
                selectbackground=CARD2, selectforeground=TEXT, padding=4)
    s.map("TCombobox", fieldbackground=[("readonly", CARD2)], foreground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", CARD2)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", "#2d3a4f")
    root.option_add("*TCombobox*Listbox.font", (F, 10))
    s.configure("TEntry", fieldbackground=CARD2, foreground=TEXT, insertcolor=TEXT, padding=5)
    s.configure("TCheckbutton", background=CARD, foreground=TEXT, focuscolor=CARD)
    s.map("TCheckbutton", background=[("active", CARD)], indicatorcolor=[("selected", ACCENT), ("!selected", CARD2)])
    s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=CARD2, borderwidth=0, thickness=6)


class FlatButton(tk.Label):
    def __init__(self, master, text, command=None, kind="primary", small=False, **kw):
        colors = {"primary": (ACCENT, ACCENT_H, "white"), "secondary": (CARD2, BORDER, TEXT),
                  "ghost": (kw.pop("bg", CARD), CARD2, TEXT), "blue": ("#1e64a8", "#2a7bd0", "white")}
        self.c_norm, self.c_hover, fg = colors[kind]
        super().__init__(master, text=text, bg=self.c_norm, fg=fg, cursor="hand2",
                         font=(FS, 9 if small else 10), padx=px(10 if small else 16), pady=px(4 if small else 8), **kw)
        self.command = command
        self.enabled = True
        self.fg = fg
        self.bind("<Enter>", lambda e: self.enabled and self.config(bg=self.c_hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.c_norm))
        self.bind("<Button-1>", lambda e: self.enabled and self.command and self.command())

    def set_enabled(self, on):
        self.enabled = on
        self.config(fg=self.fg if on else MUTED, cursor="hand2" if on else "arrow")


def card(master, title=None, **pack):
    outer = tk.Frame(master, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
    if title:
        hdr = tk.Frame(outer, bg=CARD)
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(hdr, text=title, bg=CARD, fg=TEXT, font=(FS, 11)).pack(side="left")
        outer.header = hdr
    body = tk.Frame(outer, bg=CARD)
    body.pack(fill="both", expand=True, padx=14, pady=(4, 12))
    outer.body = body
    return outer


def label(master, text="", size=10, color=TEXT, bold=False, bg=None, **kw):
    if "wraplength" in kw:
        kw["wraplength"] = px(kw["wraplength"])
    return tk.Label(master, text=text, bg=bg or master.cget("bg"), fg=color, font=(FS if bold else F, size),
                    justify="left", anchor="w", **kw)


class Gauge(tk.Canvas):
    """Animated arc gauge. set(value) -> eases toward it via tick()."""

    def __init__(self, master, title, unit, lo, hi, zones=(), size=150, digits=0):
        fsize, size = size, px(size)
        super().__init__(master, width=size, height=size * 0.86, bg=CARD, highlightthickness=0)
        self.title, self.unit, self.lo, self.hi, self.zones, self.digits = title, unit, lo, hi, zones, digits
        self.target = None
        self.shown = lo
        pad, w = px(14), px(11)
        box = (pad, pad, size - pad, size - pad)
        self.create_arc(*box, start=-30, extent=240, style="arc", width=w, outline=CARD2)
        self.arc = self.create_arc(*box, start=210, extent=0, style="arc", width=w, outline=BLUE)
        c = size / 2
        self.val = self.create_text(c, c - 4, text="--", fill=TEXT, font=(FS, int(fsize / 7)))
        self.unit_t = self.create_text(c, c + size / 9, text=unit, fill=MUTED, font=(F, 9))
        self.create_text(c, size * 0.80, text=title, fill=MUTED, font=(FS, 9))

    def set(self, v, unit=None):
        self.target = v
        if unit is not None and unit != self.unit:
            self.unit = unit
            self.itemconfig(self.unit_t, text=unit)

    def configure_range(self, lo, hi, zones):
        self.lo, self.hi, self.zones = lo, hi, zones

    def color_for(self, v):
        for a, b, col in self.zones:
            if a <= v < b:
                return col
        return BLUE

    def tick(self):
        if self.target is None:
            return
        self.shown += (self.target - self.shown) * 0.25
        if abs(self.target - self.shown) < (self.hi - self.lo) * 0.001:
            self.shown = self.target
        frac = min(1, max(0, (self.shown - self.lo) / (self.hi - self.lo)))
        self.itemconfig(self.arc, extent=-240 * frac, outline=self.color_for(self.shown))
        self.itemconfig(self.val, text=f"{self.shown:.{self.digits}f}")

    def clear(self):
        self.target = None
        self.itemconfig(self.val, text="--")
        self.itemconfig(self.arc, extent=0)


class TrimBar(tk.Canvas):
    """Centered horizontal bar for fuel trims (-25..+25%)."""

    def __init__(self, master, title, width=300):
        width = px(width)
        self.y0, self.y1 = px(24), px(36)
        super().__init__(master, width=width, height=px(46), bg=CARD, highlightthickness=0)
        self.w = width
        self.target, self.shown = None, 0.0
        self.create_text(0, px(10), text=title, anchor="w", fill=MUTED, font=(FS, 9))
        self.txt = self.create_text(width, px(10), text="--", anchor="e", fill=TEXT, font=(FS, 10))
        self.create_rectangle(0, self.y0, width, self.y1, fill=CARD2, width=0)
        self.create_line(width / 2, px(20), width / 2, px(40), fill=MUTED)
        for x in (-10, 10):
            xx = width / 2 + x / 25 * width / 2
            self.create_line(xx, px(22), xx, px(38), fill=BORDER, dash=(2, 2))
        self.bar = self.create_rectangle(width / 2, self.y0, width / 2, self.y1, fill=OK, width=0)

    def set(self, v):
        self.target = v

    def tick(self):
        if self.target is None:
            return
        self.shown += (self.target - self.shown) * 0.25
        v = max(-25, min(25, self.shown))
        x = self.w / 2 + v / 25 * self.w / 2
        col = OK if abs(v) < 10 else (WARN if abs(v) < 20 else BAD)
        self.coords(self.bar, min(self.w / 2, x), self.y0, max(self.w / 2, x), self.y1)
        self.itemconfig(self.bar, fill=col)
        self.itemconfig(self.txt, text=f"{self.shown:+.1f}%")


class Sparkline(tk.Canvas):
    def __init__(self, master, height=140):
        super().__init__(master, height=px(height), bg=CARD, highlightthickness=0)
        self.title = ""
        self.bind("<Configure>", lambda e: self.draw(self._last))
        self._last = []

    def draw(self, values, title=None, unit=""):
        self._last = values
        if title is not None:
            self.title = f"{title} ({unit})" if unit else title
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_text(8, 10, text=self.title or "Select a parameter to chart it", anchor="w", fill=MUTED, font=(FS, 9))
        vals = [v for v in values if v is not None]
        if len(vals) < 2 or w < 50:
            return
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-6:
            hi, lo = hi + 1, lo - 1
        top, bot = 26, h - 10
        n = len(values)
        pts = []
        for i, v in enumerate(values):
            if v is None:
                continue
            x = 8 + (w - 70) * i / max(1, n - 1)
            y = bot - (v - lo) / (hi - lo) * (bot - top)
            pts += [x, y]
        for frac in (0, 0.5, 1):
            y = bot - frac * (bot - top)
            self.create_line(8, y, w - 60, y, fill=CARD2)
            self.create_text(w - 54, y, text=f"{lo + frac * (hi - lo):.1f}", anchor="w", fill=MUTED, font=(F, 8))
        if len(pts) >= 4:
            poly = [pts[0], bot] + pts + [pts[-2], bot]
            self.create_polygon(*poly, fill="#1b2e45", outline="")
            self.create_line(*pts, fill=BLUE, width=2, smooth=True)


class Toast:
    def __init__(self, root):
        self.root = root
        self.frame = None
        self.job = None

    def show(self, text, color=BLUE, ms=3500):
        if self.frame:
            self.frame.destroy()
        if self.job:
            self.root.after_cancel(self.job)
        self.frame = tk.Frame(self.root, bg=CARD2, highlightthickness=1, highlightbackground=color)
        tk.Frame(self.frame, bg=color, width=4).pack(side="left", fill="y")
        tk.Label(self.frame, text=text, bg=CARD2, fg=TEXT, font=(F, 10), wraplength=px(380), justify="left",
                 padx=12, pady=10).pack(side="left")
        self.frame.place(relx=1.0, rely=1.0, x=-20, y=-20, anchor="se")
        self.job = self.root.after(ms, self.hide)

    def hide(self):
        if self.frame:
            self.frame.destroy()
            self.frame = None


class Dot(tk.Canvas):
    def __init__(self, master, color=BAD, bg=None):
        super().__init__(master, width=12, height=12, bg=bg or master.cget("bg"), highlightthickness=0)
        self.o = self.create_oval(2, 2, 10, 10, fill=color, outline="")
        self._pulse, self._on = None, True

    def set(self, color, pulse=False):
        self.itemconfig(self.o, fill=color)
        if self._pulse:
            self.after_cancel(self._pulse)
            self._pulse = None
        if pulse:
            self._color = color
            self._blink()

    def _blink(self):
        self._on = not self._on
        self.itemconfig(self.o, fill=self._color if self._on else CARD2)
        self._pulse = self.after(450, self._blink)


def draw_truck(cv, x0, y0, scale=1.0, body="#1565c0", bg=CARD):
    """Draw an original stylised full-size 2-door regular-cab pickup (side profile, facing right)."""
    def P(*pts):
        return [v * scale + (x0 if i % 2 == 0 else y0) for i, v in enumerate(pts)]
    lw = max(1, int(scale))
    cv.create_oval(*P(18, 118, 312, 130), fill="#0a0c10", outline="")                       # shadow
    # body: long bed, short regular cab with raked windshield, long high hood, tall nose
    cv.create_polygon(*P(10, 48, 146, 46, 150, 44, 154, 14, 160, 9, 204, 9, 212, 13, 242, 42,
                         300, 45, 311, 50, 315, 58, 315, 90, 307, 98, 14, 98, 10, 92),
                      fill=body, outline="#0d3c78", width=lw)
    cv.create_polygon(*P(10, 80, 315, 80, 315, 90, 307, 98, 14, 98, 10, 92), fill="#0b2e5c", outline="")
    cv.create_line(*P(12, 62, 312, 62), fill="#1e88e5", width=lw)                           # body crease
    # glass: one side window
    cv.create_polygon(*P(164, 15, 203, 15, 230, 41, 160, 41), fill="#1a2430", outline="#0b0f14")
    cv.create_line(*P(170, 18, 182, 18), fill="#3b4a5c", width=lw)                          # glint
    # single door / handle / mirror
    for x in (152, 236):
        cv.create_line(*P(x, 44, x, 80), fill="#0d3c78", width=lw)
    cv.create_line(*P(152, 44, 236, 44), fill="#0d3c78", width=lw)
    cv.create_rectangle(*P(160, 52, 170, 54), fill="#e0e0e0", outline="")
    cv.create_polygon(*P(228, 32, 238, 30, 240, 40, 230, 40), fill="#2b2f36", outline="")
    # bed rail + tail light
    cv.create_line(*P(10, 50, 146, 48), fill="#e6e6e6", width=max(1, int(1.6 * scale)))
    cv.create_rectangle(*P(10, 52, 16, 66), fill="#ff5252", outline="")
    # big chrome grille, headlight, bumper
    cv.create_rectangle(*P(303, 52, 316, 80), fill="#c9ced6", outline="#7d848e")
    for yy in (57, 62, 67, 72, 77):
        cv.create_line(*P(304, yy, 315, yy), fill="#7d848e")
    cv.create_polygon(*P(288, 46, 304, 48, 304, 57, 290, 57), fill="#fff8e1", outline="#c9ced6")
    cv.create_rectangle(*P(296, 82, 318, 92), fill="#c9ced6", outline="")
    cv.create_rectangle(*P(6, 82, 14, 92), fill="#c9ced6", outline="")
    for cx in (78, 258):                                                                    # wheels
        cv.create_oval(*P(cx - 31, 68, cx + 31, 130), fill=bg, outline="")
        cv.create_oval(*P(cx - 26, 73, cx + 26, 125), fill="#101216", outline="#2a2f38", width=lw)
        cv.create_oval(*P(cx - 16, 83, cx + 16, 115), fill="#a4abb5", outline="#d5dae1", width=lw)
        for dx, dy in ((0, -9), (9, 0), (0, 9), (-9, 0)):
            cv.create_oval(*P(cx + dx - 2, 99 + dy - 2, cx + dx + 2, 99 + dy + 2), fill="#5d646e", outline="")
        cv.create_oval(*P(cx - 4, 95, cx + 4, 103), fill="#3a3f48", outline="")


def dark_text(master, height=10, **kw):
    t = tk.Text(master, height=height, bg=CARD, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word",
                font=(F, 10), padx=6, pady=6, selectbackground="#2d3a4f", highlightthickness=0, **kw)
    return t


def scrolled(master, widget_factory):
    frame = tk.Frame(master, bg=CARD)
    w = widget_factory(frame)
    sb = ttk.Scrollbar(frame, orient="vertical", command=w.yview)
    w.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    w.pack(side="left", fill="both", expand=True)
    return frame, w
