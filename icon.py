"""AllMakesFree logo: a little blue pickup truck, rendered from simple shapes (no image files needed).
Used for the in-app logo, the window/taskbar icon, and (via write_ico) the .exe icon."""
import struct
import zlib

RED, DARK_RED, GLASS = (21, 101, 192), (11, 46, 92), (28, 38, 51)  # blue for AllMakesFree
TIRE, RIM, CHROME, LAMP = (17, 17, 20), (170, 176, 186), (205, 210, 216), (255, 241, 200)


def _shape(x, y):
    """Colour at (x, y) in a 64x64 design space, or None for transparent."""
    for cx in (16, 49):                                   # wheels
        d = (x - cx) ** 2 + (y - 45) ** 2
        if d <= 3.6 ** 2:
            return RIM
        if d <= 7.6 ** 2:
            return TIRE
        if d <= 9.4 ** 2 and y > 36:
            return None                                   # wheel-arch gap
    if 34 <= x <= 43 + (y - 21) * 0.75 and 21 <= y <= 28:
        return GLASS                                      # one side window (2-door regular cab)
    if 58 <= x <= 61.5 and 31 <= y <= 39:
        return CHROME
    if 54 <= x <= 60 and 28 <= y <= 30.5:
        return LAMP
    if 4 <= x <= 61 and 40 <= y <= 44:
        return DARK_RED
    if 4 <= x <= 61 and 30 <= y <= 40:
        return RED
    if 4 <= x <= 31 and 27 <= y <= 30:
        return RED                                        # long bed
    if 31 <= x <= 44 + max(0, (y - 18)) * 0.85 and 18 <= y <= 30:
        return RED                                        # short regular cab + windshield slope
    if 44 <= x <= 60 and 27 <= y <= 30:
        return RED                                        # hood
    return None


def render(size, ss=4):
    """Return rows of (r, g, b, a) with ss x ss supersampling for smooth edges."""
    rows = []
    k = 64.0 / size
    for py in range(size):
        row = []
        for px in range(size):
            r = g = b = a = 0
            for sy in range(ss):
                for sx in range(ss):
                    c = _shape((px + (sx + 0.5) / ss) * k, (py + (sy + 0.5) / ss) * k)
                    if c:
                        r += c[0]; g += c[1]; b += c[2]; a += 1
            n = ss * ss
            row.append((r // a, g // a, b // a, 255 * a // n) if a else (0, 0, 0, 0))
        rows.append(row)
    return rows


def photoimage(root, size, bg):
    """Tk PhotoImage of the logo blended onto background colour bg ('#rrggbb')."""
    import tkinter as tk
    br, bgc, bb = int(bg[1:3], 16), int(bg[3:5], 16), int(bg[5:7], 16)
    img = tk.PhotoImage(master=root, width=size, height=size)
    data = []
    for row in render(size):
        cells = []
        for r, g, b, a in row:
            f = a / 255
            cells.append("#%02x%02x%02x" % (int(r * f + br * (1 - f)), int(g * f + bgc * (1 - f)), int(b * f + bb * (1 - f))))
        data.append("{" + " ".join(cells) + "}")
    img.put(" ".join(data))
    return img


def window_icon(root, size=64):
    """PhotoImage with transparency for the title bar / taskbar."""
    import tkinter as tk
    img = tk.PhotoImage(master=root, width=size, height=size)
    rows = render(size)
    img.put(" ".join("{" + " ".join("#%02x%02x%02x" % p[:3] for p in row) + "}" for row in rows))
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p[3] < 110:
                img.transparency_set(x, y, True)
    return img


def _png(rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def write_ico(path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    pngs = [_png(render(s, ss=4 if s <= 64 else 2)) for s in sizes]
    out = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    for s, data in zip(sizes, pngs):
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(path, "wb") as f:
        f.write(out + b"".join(pngs))


if __name__ == "__main__":
    import sys
    write_ico(sys.argv[1] if len(sys.argv) > 1 else "AllMakesFree.ico")
    with open((sys.argv[1] if len(sys.argv) > 1 else "AllMakesFree.ico").replace(".ico", ".png"), "wb") as f:
        f.write(_png(render(256, ss=2)))
