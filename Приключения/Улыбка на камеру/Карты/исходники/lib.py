"""Мини-библиотека для тактических карт: координаты в метрах, 1 клетка = 1 м."""
import math

FONT = "Arial, 'Helvetica Neue', 'DejaVu Sans', sans-serif"

FLOORS = {
    "lam":   "#eadcc1",   # ламинат / паркет
    "tile":  "#d6e1e6",   # плитка
    "kit":   "#e4e0d2",   # кухня (линолеум)
    "lino":  "#dcd6ca",   # общий холл / линолеум
    "shop":  "#e9e6df",   # керамогранит магазина
    "back":  "#d9d3c7",   # служебные помещения
    "loggia":"#cfc8bb",
    "stairs":"#cfcac2",
    "snow":  "#f3f6f9",
    "asph":  "#b9bdc1",
    "walk":  "#d4d2cd",
    "carpet":"#b9876b",
    "neigh": "#cfcdc9",
}
WALL = "#3b3b3e"


class Map:
    def __init__(self, title, subtitle, x0, y0, x1, y1, S=64, legend_w=430):
        self.S, self.x0, self.y0, self.x1, self.y1 = S, x0, y0, x1, y1
        self.title, self.subtitle = title, subtitle
        self.pad, self.head = 30, 70
        self.legend_w = legend_w
        self.layers = {k: [] for k in ("floor", "deco", "furn", "grid", "wall", "top", "label")}
        self.legend = []      # (номер, текст)
        self.symbols = []     # (svg-фрагмент-рисовальщик, текст)

    # --- координаты
    def X(self, x): return self.pad + (x - self.x0) * self.S
    def Y(self, y): return self.pad + self.head + (y - self.y0) * self.S
    def L(self, d): return d * self.S

    @property
    def W(self): return self.pad * 2 + (self.x1 - self.x0) * self.S + self.legend_w
    @property
    def H(self): return max(self.pad * 2 + self.head + (self.y1 - self.y0) * self.S, 0)

    def add(self, layer, s): self.layers[layer].append(s)

    # --- полы
    def floor(self, x1, y1, x2, y2, kind="lam", layer="floor", op=1):
        self.add(layer, f'<rect x="{self.X(x1):.1f}" y="{self.Y(y1):.1f}" width="{self.L(x2-x1):.1f}" '
                        f'height="{self.L(y2-y1):.1f}" fill="{FLOORS.get(kind, kind)}" opacity="{op}"/>')

    def floorpoly(self, pts, kind="lam", layer="floor"):
        p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
        self.add(layer, f'<polygon points="{p}" fill="{FLOORS.get(kind, kind)}"/>')

    # --- стены
    def wall(self, x1, y1, x2, y2, color=WALL):
        self.add("wall", f'<rect x="{self.X(min(x1,x2)):.1f}" y="{self.Y(min(y1,y2)):.1f}" '
                         f'width="{self.L(abs(x2-x1)):.1f}" height="{self.L(abs(y2-y1)):.1f}" fill="{color}"/>')

    def wallpoly(self, pts, color=WALL):
        p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
        self.add("wall", f'<polygon points="{p}" fill="{color}"/>')

    def door(self, x1, y1, x2, y2, hinge="start", swing=1, gap="#f2ece0", double=False, label=None):
        """Проём в стене (прямоугольник поверх стены) + полотно и дуга открывания.
        swing=+1: открывается в сторону роста координаты, перпендикулярной стене."""
        self.add("wall", f'<rect x="{self.X(x1):.1f}" y="{self.Y(y1):.1f}" width="{self.L(x2-x1):.1f}" '
                         f'height="{self.L(y2-y1):.1f}" fill="{gap}"/>')
        horiz = (x2 - x1) >= (y2 - y1)
        leaves = [("start", None), ("end", None)] if double else [(hinge, None)]
        for h, _ in leaves:
            if horiz:
                w = (x2 - x1) / (2 if double else 1)
                face = y2 if swing > 0 else y1
                hx = x1 if h == "start" else x2
                ox = hx + (w if h == "start" else -w)
                ey = face + swing * w
                sweep = self._sweep(hx, face, hx, ey, ox, face)
                self.add("top", f'<line x1="{self.X(hx):.1f}" y1="{self.Y(face):.1f}" x2="{self.X(hx):.1f}" y2="{self.Y(ey):.1f}" stroke="#55504a" stroke-width="2.4"/>')
                self.add("top", f'<path d="M{self.X(hx):.1f},{self.Y(ey):.1f} A{self.L(w):.1f},{self.L(w):.1f} 0 0 {sweep} {self.X(ox):.1f},{self.Y(face):.1f}" fill="none" stroke="#7a736a" stroke-width="1" stroke-dasharray="4 3"/>')
            else:
                w = (y2 - y1) / (2 if double else 1)
                face = x2 if swing > 0 else x1
                hy = y1 if h == "start" else y2
                oy = hy + (w if h == "start" else -w)
                ex = face + swing * w
                sweep = self._sweep(face, hy, ex, hy, face, oy)
                self.add("top", f'<line x1="{self.X(face):.1f}" y1="{self.Y(hy):.1f}" x2="{self.X(ex):.1f}" y2="{self.Y(hy):.1f}" stroke="#55504a" stroke-width="2.4"/>')
                self.add("top", f'<path d="M{self.X(ex):.1f},{self.Y(hy):.1f} A{self.L(w):.1f},{self.L(w):.1f} 0 0 {sweep} {self.X(face):.1f},{self.Y(oy):.1f}" fill="none" stroke="#7a736a" stroke-width="1" stroke-dasharray="4 3"/>')
        if label:
            self.text((x1 + x2) / 2, (y1 + y2) / 2, label, size=10, color="#fff", bold=True)

    @staticmethod
    def _sweep(cx, cy, ax, ay, bx, by):
        # направление дуги от A к B вокруг центра C (в экранных координатах y вниз)
        cross = (ax - cx) * (by - cy) - (ay - cy) * (bx - cx)
        return 1 if cross > 0 else 0

    def window(self, x1, y1, x2, y2):
        self.add("wall", f'<rect x="{self.X(x1):.1f}" y="{self.Y(y1):.1f}" width="{self.L(x2-x1):.1f}" '
                         f'height="{self.L(y2-y1):.1f}" fill="#cfe7f4" stroke="#4f7488" stroke-width="1"/>')
        if (x2 - x1) > (y2 - y1):
            ym = (y1 + y2) / 2
            self.add("wall", f'<line x1="{self.X(x1):.1f}" y1="{self.Y(ym):.1f}" x2="{self.X(x2):.1f}" y2="{self.Y(ym):.1f}" stroke="#4f7488" stroke-width="1"/>')
        else:
            xm = (x1 + x2) / 2
            self.add("wall", f'<line x1="{self.X(xm):.1f}" y1="{self.Y(y1):.1f}" x2="{self.X(xm):.1f}" y2="{self.Y(y2):.1f}" stroke="#4f7488" stroke-width="1"/>')

    # --- мебель и предметы
    def box(self, x1, y1, x2, y2, label=None, fill="#ffffff", stroke="#6b645b", size=10, layer="furn",
            dash=None, rx=2, op=1, tcolor="#3a352f", sw=1.3, rot=0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(layer, f'<rect x="{self.X(x1):.1f}" y="{self.Y(y1):.1f}" width="{self.L(x2-x1):.1f}" height="{self.L(y2-y1):.1f}" '
                        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{d}/>')
        if label:
            self.text((x1 + x2) / 2, (y1 + y2) / 2, label, size=size, color=tcolor, layer=layer, rot=rot)

    def circle(self, x, y, r, fill="#fff", stroke="#6b645b", label=None, size=10, layer="furn", dash=None, sw=1.3, op=1, tcolor="#3a352f"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(layer, f'<circle cx="{self.X(x):.1f}" cy="{self.Y(y):.1f}" r="{self.L(r):.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{d}/>')
        if label:
            self.text(x, y, label, size=size, layer=layer, color=tcolor)

    def line(self, pts, color="#444", w=1.5, dash=None, layer="furn", op=1, curve=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        if curve and len(pts) >= 3:
            path = f"M{self.X(pts[0][0]):.1f},{self.Y(pts[0][1]):.1f} "
            for i in range(1, len(pts) - 1):
                mx = (pts[i][0] + pts[i + 1][0]) / 2
                my = (pts[i][1] + pts[i + 1][1]) / 2
                path += f"Q{self.X(pts[i][0]):.1f},{self.Y(pts[i][1]):.1f} {self.X(mx):.1f},{self.Y(my):.1f} "
            path += f"L{self.X(pts[-1][0]):.1f},{self.Y(pts[-1][1]):.1f}"
            self.add(layer, f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"{d}/>')
        else:
            p = " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)
            self.add(layer, f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}"{d}/>')

    def arrow(self, x1, y1, x2, y2, color="#b3261e", w=2, dash=None, layer="top"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(layer, f'<line x1="{self.X(x1):.1f}" y1="{self.Y(y1):.1f}" x2="{self.X(x2):.1f}" y2="{self.Y(y2):.1f}" '
                        f'stroke="{color}" stroke-width="{w}" marker-end="url(#arr)"{d}/>')

    def text(self, x, y, s, size=11, color="#3a352f", bold=False, layer="label", anchor="middle", italic=False, rot=0, halo=False):
        lines = s.split("\n")
        fw = "bold" if bold else "normal"
        fs = "italic" if italic else "normal"
        tr = f' transform="rotate({rot} {self.X(x):.1f} {self.Y(y):.1f})"' if rot else ""
        out = []
        n = len(lines)
        for i, ln in enumerate(lines):
            dy = (i - (n - 1) / 2) * size * 1.15 + size * 0.36
            base = (f'<text x="{self.X(x):.1f}" y="{self.Y(y) + dy:.1f}" font-family="{FONT}" font-size="{size}" '
                    f'font-weight="{fw}" font-style="{fs}" text-anchor="{anchor}"')
            if halo:
                out.append(base + f' fill="#fbf8f2" stroke="#fbf8f2" stroke-width="3.5" stroke-linejoin="round" opacity="0.9">{esc(ln)}</text>')
            out.append(base + f' fill="{color}">{esc(ln)}</text>')
        self.add(layer, f'<g{tr}>' + "".join(out) + "</g>")

    def room_label(self, x, y, name, area=None, size=13):
        s = name if area is None else f"{name}\n{area}"
        self.text(x, y, s, size=size, color="#5b5348", bold=False, layer="label", italic=True, halo=True)

    def key(self, x, y, n, text, color="#b3261e"):
        """Номерная метка на карте + строка в легенде."""
        self.add("label", f'<circle cx="{self.X(x):.1f}" cy="{self.Y(y):.1f}" r="11" fill="{color}" stroke="#fff" stroke-width="2"/>')
        self.add("label", f'<text x="{self.X(x):.1f}" y="{self.Y(y)+4.5:.1f}" font-family="{FONT}" font-size="13" font-weight="bold" fill="#fff" text-anchor="middle">{n}</text>')
        self.legend.append((n, text, color))

    def token_spot(self, x, y, label, r=0.4):
        """Пустое место под фишку персонажа."""
        self.circle(x, y, r, fill="#ffffff", stroke="#b3261e", dash="5 3", sw=2, layer="top", op=0.85)
        self.text(x, y + r + 0.22, label, size=10, color="#b3261e", bold=True, layer="label", halo=True)

    def camera(self, x, y, ang, fov=70, rng=2.2, label=None):
        """Камера с конусом обзора. ang — направление в градусах (0 = вправо, 90 = вниз)."""
        a1, a2 = math.radians(ang - fov / 2), math.radians(ang + fov / 2)
        p1 = (x + rng * math.cos(a1), y + rng * math.sin(a1))
        p2 = (x + rng * math.cos(a2), y + rng * math.sin(a2))
        self.add("deco", f'<path d="M{self.X(x):.1f},{self.Y(y):.1f} L{self.X(p1[0]):.1f},{self.Y(p1[1]):.1f} '
                         f'A{self.L(rng):.1f},{self.L(rng):.1f} 0 0 1 {self.X(p2[0]):.1f},{self.Y(p2[1]):.1f} Z" '
                         f'fill="#e0b13a" opacity="0.18" stroke="#c99a22" stroke-width="0.8" stroke-dasharray="3 3"/>')
        self.add("top", cam_icon(self.X(x), self.Y(y), ang))
        if label:
            self.text(x, y - 0.32, label, size=9, color="#7a5a00", layer="label", halo=True)

    def phone(self, x, y, ang):
        """Телефон на штативе, экраном к центру кольца (ang — куда смотрит экран)."""
        cx, cy = self.X(x), self.Y(y)
        self.add("top", f'<g transform="rotate({ang+90:.1f} {cx:.1f} {cy:.1f})">'
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="none" stroke="#777" stroke-width="0.8" stroke-dasharray="2 2"/>'
                        f'<rect x="{cx-6:.1f}" y="{cy-3:.1f}" width="12" height="6" rx="1.5" fill="#222" stroke="#9fd3ff" stroke-width="1.4"/></g>')

    def ringlamp(self, x, y):
        cx, cy = self.X(x), self.Y(y)
        self.add("top", f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="none" stroke="#fff6c8" stroke-width="5"/>'
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="none" stroke="#c9a400" stroke-width="1.2"/>')

    def cord(self, pts, color="#e07b20"):
        self.line(pts, color=color, w=2.2, layer="deco", curve=True)

    def snow_steps(self, pts, color="#7c8794"):
        """Цепочка следов на снегу."""
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            d = math.hypot(bx - ax, by - ay)
            n = max(1, int(d / 0.45))
            ang = math.degrees(math.atan2(by - ay, bx - ax))
            for k in range(n):
                t = k / n
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                off = 0.1 if k % 2 else -0.1
                nx, ny = -(by - ay) / d * off, (bx - ax) / d * off
                cx, cy = self.X(px + nx), self.Y(py + ny)
                self.add("deco", f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="4" ry="2.2" fill="{color}" opacity="0.55" transform="rotate({ang:.1f} {cx:.1f} {cy:.1f})"/>')

    def stairs(self, x1, y1, x2, y2, n=10, vertical=True, label=None):
        self.box(x1, y1, x2, y2, fill=FLOORS["stairs"], stroke="#8a847a", layer="furn", rx=0)
        for i in range(1, n):
            if vertical:
                yy = y1 + (y2 - y1) * i / n
                self.line([(x1, yy), (x2, yy)], color="#8a847a", w=1, layer="furn")
            else:
                xx = x1 + (x2 - x1) * i / n
                self.line([(xx, y1), (xx, y2)], color="#8a847a", w=1, layer="furn")
        if label:
            self.text((x1 + x2) / 2, (y1 + y2) / 2, label, size=10, color="#4b463f", halo=True)

    def add_symbol(self, svg_fn, text):
        self.symbols.append((svg_fn, text))

    # --- сборка
    def grid(self):
        S = self.S
        x0p, y0p = self.X(self.x0), self.Y(self.y0)
        x1p, y1p = self.X(self.x1), self.Y(self.y1)
        import math as _m
        xs = range(_m.ceil(self.x0), _m.floor(self.x1) + 1)
        ys = range(_m.ceil(self.y0), _m.floor(self.y1) + 1)
        for x in xs:
            self.add("grid", f'<line x1="{self.X(x):.1f}" y1="{y0p:.1f}" x2="{self.X(x):.1f}" y2="{y1p:.1f}"/>')
        for y in ys:
            self.add("grid", f'<line x1="{x0p:.1f}" y1="{self.Y(y):.1f}" x2="{x1p:.1f}" y2="{self.Y(y):.1f}"/>')

    def render(self, notes=()):
        self.grid()
        W, H = self.W, self.H
        mapw = (self.x1 - self.x0) * self.S
        lx = self.pad * 2 + mapw - 10
        # высота легенды
        need = self.head + 40 + len(self.symbols) * 26 + 40
        for n, t, c in self.legend:
            need += 18 * (1 + len(wrap(t, 46)) - 1) + 8
        for t in notes:
            need += 16 * len(wrap(t, 54)) + 6
        H = max(H, need + 120)
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
               '<defs>'
               '<pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
               '<rect width="10" height="10" fill="#d4d4d4"/><line x1="0" y1="0" x2="0" y2="10" stroke="#b5b5b5" stroke-width="4"/></pattern>'
               '<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
               '<path d="M0,0 L10,5 L0,10 z" fill="#b3261e"/></marker>'
               '</defs>',
               f'<rect width="{W:.0f}" height="{H:.0f}" fill="#fbfaf7"/>',
               f'<rect x="{self.X(self.x0):.1f}" y="{self.Y(self.y0):.1f}" width="{mapw:.1f}" height="{(self.y1-self.y0)*self.S:.1f}" fill="#ecebe7"/>']
        for layer in ("floor", "deco", "furn"):
            out += self.layers[layer]
        out.append('<g stroke="#000" stroke-opacity="0.13" stroke-width="1">' + "".join(self.layers["grid"]) + "</g>")
        for layer in ("wall", "top", "label"):
            out += self.layers[layer]
        out.append(f'<rect x="{self.X(self.x0):.1f}" y="{self.Y(self.y0):.1f}" width="{mapw:.1f}" height="{(self.y1-self.y0)*self.S:.1f}" fill="none" stroke="#6d665c" stroke-width="1.5"/>')
        # заголовок
        out.append(f'<text x="{self.pad}" y="{self.pad + 26}" font-family="{FONT}" font-size="24" font-weight="bold" fill="#2d2924">{esc(self.title)}</text>')
        out.append(f'<text x="{self.pad}" y="{self.pad + 50}" font-family="{FONT}" font-size="14" fill="#6b645b">{esc(self.subtitle)}</text>')
        # легенда
        y = self.pad + self.head + 4
        out.append(f'<text x="{lx}" y="{y:.0f}" font-family="{FONT}" font-size="16" font-weight="bold" fill="#2d2924">Ключ</text>')
        y += 26
        for n, t, c in self.legend:
            out.append(f'<circle cx="{lx+11}" cy="{y-5}" r="10" fill="{c}"/>'
                       f'<text x="{lx+11}" y="{y-0.5}" font-family="{FONT}" font-size="12" font-weight="bold" fill="#fff" text-anchor="middle">{n}</text>')
            for i, ln in enumerate(wrap(t, 46)):
                out.append(f'<text x="{lx+28}" y="{y + i*17:.0f}" font-family="{FONT}" font-size="13" fill="#2d2924">{esc(ln)}</text>')
                last = i
            y += 17 * (last + 1) + 8
        if self.symbols:
            y += 10
            out.append(f'<text x="{lx}" y="{y:.0f}" font-family="{FONT}" font-size="16" font-weight="bold" fill="#2d2924">Обозначения</text>')
            y += 24
            for fn, t in self.symbols:
                out.append(fn(lx + 14, y - 5))
                out.append(f'<text x="{lx+36}" y="{y:.0f}" font-family="{FONT}" font-size="13" fill="#2d2924">{esc(t)}</text>')
                y += 26
        if notes:
            y += 8
            for t in notes:
                for i, ln in enumerate(wrap(t, 54)):
                    out.append(f'<text x="{lx}" y="{y:.0f}" font-family="{FONT}" font-size="12" fill="#6b645b" font-style="italic">{esc(ln)}</text>')
                    y += 16
                y += 6
        # масштаб
        sy = H - self.pad - 10
        out.append(f'<g font-family="{FONT}" font-size="12" fill="#2d2924">'
                   f'<rect x="{lx}" y="{sy-8}" width="{self.S}" height="8" fill="#2d2924"/>'
                   f'<rect x="{lx+self.S}" y="{sy-8}" width="{self.S}" height="8" fill="#fff" stroke="#2d2924"/>'
                   f'<rect x="{lx+2*self.S}" y="{sy-8}" width="{self.S}" height="8" fill="#2d2924"/>'
                   f'<text x="{lx}" y="{sy+12}">0</text><text x="{lx+3*self.S}" y="{sy+12}" text-anchor="middle">3 м</text>'
                   f'<text x="{lx+3*self.S+20}" y="{sy-1}">1 клетка = 1 м</text></g>')
        out.append("</svg>")
        return "\n".join(out)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(t, n):
    words, lines, cur = t.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def cam_icon(cx, cy, ang):
    return (f'<g transform="rotate({ang:.1f} {cx:.1f} {cy:.1f})">'
            f'<rect x="{cx-6:.1f}" y="{cy-4:.1f}" width="10" height="8" rx="1.5" fill="#2d2924"/>'
            f'<polygon points="{cx+4:.1f},{cy-2.5:.1f} {cx+9:.1f},{cy-4.5:.1f} {cx+9:.1f},{cy+4.5:.1f} {cx+4:.1f},{cy+2.5:.1f}" fill="#2d2924"/>'
            f'<circle cx="{cx-1:.1f}" cy="{cy:.1f}" r="1.6" fill="#e04a3a"/></g>')


# символы для легенды
def sym_camera(x, y): return cam_icon(x, y, 0)
def sym_token(x, y): return f'<circle cx="{x}" cy="{y}" r="10" fill="#fff" stroke="#b3261e" stroke-width="2" stroke-dasharray="5 3"/>'
def sym_door(x, y): return (f'<line x1="{x-10}" y1="{y+8}" x2="{x-10}" y2="{y-10}" stroke="#55504a" stroke-width="2.4"/>'
                            f'<path d="M{x-10},{y-10} A18,18 0 0 1 {x+8},{y+8}" fill="none" stroke="#7a736a" stroke-dasharray="4 3"/>')
def sym_window(x, y): return f'<rect x="{x-12}" y="{y-4}" width="24" height="8" fill="#cfe7f4" stroke="#4f7488"/><line x1="{x-12}" y1="{y}" x2="{x+12}" y2="{y}" stroke="#4f7488"/>'
def sym_phone(x, y): return f'<rect x="{x-6}" y="{y-3}" width="12" height="6" rx="1.5" fill="#222" stroke="#9fd3ff" stroke-width="1.4"/>'
def sym_ring(x, y): return f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#fff6c8" stroke-width="5"/><circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#c9a400" stroke-width="1.2"/>'
def sym_cord(x, y): return f'<path d="M{x-12},{y} q6,-8 12,0 t12,0" fill="none" stroke="#e07b20" stroke-width="2.2"/>'
def sym_steps(x, y): return "".join(f'<ellipse cx="{x-10+i*7}" cy="{y + (2 if i%2 else -2)}" rx="3.5" ry="2" fill="#7c8794" opacity="0.6"/>' for i in range(4))
def sym_route(x, y): return f'<line x1="{x-12}" y1="{y}" x2="{x+10}" y2="{y}" stroke="#b3261e" stroke-width="2" stroke-dasharray="6 4" marker-end="url(#arr)"/>'
def sym_empty(x, y): return f'<rect x="{x-12}" y="{y-7}" width="24" height="14" fill="#fff" stroke="#b3261e" stroke-dasharray="3 2"/>'
def sym_neigh(x, y): return f'<rect x="{x-12}" y="{y-8}" width="24" height="16" fill="#cfcdc9" stroke="#aaa"/>'
