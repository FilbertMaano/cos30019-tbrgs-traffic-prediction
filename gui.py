"""
TBRGS — Traffic-Based Route Guidance System
Desktop application built with PyQt5.
Run: python3 gui.py
"""
import sys, os, math, threading, datetime, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QComboBox, QScrollArea, QFrame, QGridLayout,
    QDateTimeEdit, QSizePolicy, QDialog
)
from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPointF, QRectF, QDateTime, QDate, QTime, QUrl
)
from PyQt5.QtGui import (
    QPainter, QPainterPath, QPen, QBrush, QColor, QLinearGradient,
    QRadialGradient, QFont, QPalette, QFontMetrics, QDesktopServices
)

# ── SCATS Sites ───────────────────────────────────────────────────────────────
SITES = {
    970:  (-37.867303, 145.091511, "High St / Warrigal Rd"),
    2000: (-37.851923, 145.094324, "Warrigal Rd / Toorak Rd"),
    2200: (-37.816540, 145.098047, "Union Rd / Maroondah Hwy"),
    2820: (-37.794785, 145.030465, "Earl St / Princess St"),
    2825: (-37.786610, 145.062020, "Burke Rd / Eastern Fwy"),
    2827: (-37.781739, 145.077331, "Bulleen Rd / Thompsons Rd"),
    2846: (-37.861304, 145.057875, "SE Arterial / High St"),
    3001: (-37.814565, 145.022210, "High St / Barkers Rd"),
    3002: (-37.815162, 145.026572, "Denmark St / Barkers Rd"),
    3120: (-37.822895, 145.057288, "Burke Rd / Canterbury Rd"),
    3122: (-37.823857, 145.064393, "Canterbury Rd / Stanhope Gv"),
    3126: (-37.827847, 145.098577, "Canterbury Rd / Warrigal Rd"),
    3127: (-37.825227, 145.077947, "Balwyn Rd / Canterbury Rd"),
    3180: (-37.796213, 145.083507, "Doncaster Rd / Balwyn Rd"),
    3662: (-37.808953, 145.027457, "Princess St / High St"),
    3682: (-37.837475, 145.096868, "Warrigal Rd / Riversdale Rd"),
    3685: (-37.854871, 145.093924, "Warrigal Rd / Highbury Rd"),
    3804: (-37.833642, 145.062392, "Trafalgar Rd / Riversdale Rd"),
    3812: (-37.837490, 145.060865, "Trafalgar Rd / Camberwell Rd"),
    4030: (-37.795330, 145.061607, "Burke Rd / Doncaster Rd"),
    4032: (-37.802297, 145.061230, "Burke Rd / Harp Rd"),
    4034: (-37.811850, 145.059405, "Burke Rd / Whitehorse Rd"),
    4035: (-37.818156, 145.058123, "Burke Rd / Mont Albert Rd"),
    4040: (-37.832872, 145.055423, "Burke Rd / Riversdale Rd"),
    4043: (-37.847160, 145.052627, "Burke Rd / Toorak Rd"),
    4051: (-37.794143, 145.069333, "Doncaster Rd / Bulleen Rd"),
    4057: (-37.804969, 145.081760, "Balwyn Rd / Belmore Rd"),
    4063: (-37.814372, 145.080005, "Balwyn Rd / Whitehorse Rd"),
    4262: (-37.821550, 145.015030, "Bridge Rd / Burwood Rd"),
    4263: (-37.823056, 145.024958, "Power St / Burwood Rd"),
    4264: (-37.824105, 145.034006, "Glenferrie Rd / Burwood Rd"),
    4266: (-37.825297, 145.043447, "Burwood Rd / Auburn Rd"),
    4270: (-37.830228, 145.032815, "Glenferrie Rd / Riversdale Rd"),
    4272: (-37.831883, 145.046393, "Riversdale Rd / Tooronga Rd"),
    4273: (-37.846590, 145.044430, "Tooronga Rd / Toorak Rd"),
    4321: (-37.800838, 145.049119, "High St / Harp St"),
    4324: (-37.809332, 145.036848, "Cotham Rd / Glenferrie Rd"),
    4335: (-37.806215, 145.035250, "High St / Charles St"),
    4812: (-37.828913, 145.015587, "Swan St / Madden Gv"),
    4821: (-37.812965, 145.008470, "Walmer St / Victoria St"),
}

ROADS = [
    (2000,3682),(3682,3126),(3126,2200),(2000,3685),(3685,970),
    (3682,3804),(3804,4040),(4040,4035),(4035,4034),(4034,4032),(4032,4030),(4030,2825),
    (4040,3812),(3812,3122),(3122,3127),(3127,4057),(4057,4063),(4063,2200),
    (3127,3120),(3120,4035),(3120,4266),(4266,4264),(4264,4270),(4270,3002),(3002,3001),
    (4264,4263),(4263,3662),(3662,3001),(4273,4043),(4043,2846),
    (4040,4272),(4272,4273),(4270,4263),(4262,4812),(4812,4821),
    (3180,4057),(3180,4051),(4051,2827),(4321,4324),(4324,4335),
    (4335,3662),(4324,4264),(2825,2827),(2827,2820),(2820,3662),
    (3682,3127),(4040,4266),(3120,3122),(3804,3812),(4030,4321),
]

# 5 distinct route colours
ROUTE_COLORS = [
    QColor("#8b5cf6"),  # Purple  — Route 1
    QColor("#3b82f6"),  # Blue    — Route 2
    QColor("#10b981"),  # Teal    — Route 3
    QColor("#f59e0b"),  # Amber   — Route 4
    QColor("#ef4444"),  # Red     — Route 5
]

# Time-of-day ETA multipliers (peak = slower)
def time_multiplier(hour: int) -> float:
    if 7 <= hour <= 9:   return 1.45   # Morning peak
    if 16 <= hour <= 18: return 1.40   # Evening peak
    if 11 <= hour <= 13: return 1.15   # Midday
    if 22 <= hour or hour <= 5: return 0.85  # Late night
    return 1.0

# ── Search Worker ─────────────────────────────────────────────────────────────
def get_flow_by_day_slot(df, day_name: str, slot: int) -> dict:
    """
    Map any future date to the matching day-of-week traffic pattern
    from October 2006 dataset.
    e.g. future Tuesday 08:30 -> average of all Tuesdays in Oct 2006 at slot 34
    """
    import pandas as pd
    v_col = f"V{slot:02d}"

    # Add day-of-week column if not present
    df2 = df.copy()
    if "_dow" not in df2.columns:
        df2["_dow"] = pd.to_datetime(df2["date"], errors="coerce").dt.day_name()

    df_day = df2[df2["_dow"] == day_name]
    if df_day.empty:
        df_day = df2  # fallback to all days

    # Get V columns
    v_cols = [c for c in df_day.columns if str(c).startswith("V") and str(c)[1:].isdigit()]
    if not v_cols:
        return {}

    if v_col not in df_day.columns:
        # fallback to average across all slots
        flow_dict = {}
        for sid, grp in df_day.groupby("site_id"):
            flow_dict[int(sid)] = float(grp[v_cols].mean().mean()) * 4
        return flow_dict

    flow_dict = {}
    for sid, grp in df_day.groupby("site_id"):
        val = grp[v_col].mean()
        flow_dict[int(sid)] = float(val) * 4 if not pd.isna(val) else 400.0
    return flow_dict


class SearchWorker(QThread):
    done  = pyqtSignal(list, dict)
    error = pyqtSignal(str)

    def __init__(self, tbrgs, origin, dest, slot, k, hour, day_name,
                 model=None, scaler=None):
        super().__init__()
        self.tbrgs    = tbrgs
        self.origin   = origin
        self.dest     = dest
        self.slot     = slot
        self.k        = k
        self.hour     = hour
        self.day_name = day_name
        self.model    = model
        self.scaler   = scaler

    def run(self):
        try:
            # Get flow using day-of-week pattern from October 2006
            flow_dict = get_flow_by_day_slot(self.tbrgs.df, self.day_name, self.slot)

            # If CNN-LSTM available, blend ML prediction with day-of-week pattern
            if self.model and self.scaler:
                try:
                    from data_pipeline import get_all_site_predictions
                    ml_flow = get_all_site_predictions(
                        self.model, self.scaler,
                        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "data/Scats Data October 2006.xls"))
                    # 60% ML + 40% day-of-week historical
                    for sid in flow_dict:
                        if sid in ml_flow:
                            flow_dict[sid] = 0.6*ml_flow[sid] + 0.4*flow_dict[sid]
                except Exception:
                    pass

            # Apply time-of-day multiplier
            mult = time_multiplier(self.hour)
            flow_dict = {k: v * mult for k, v in flow_dict.items()}

            self.tbrgs.update_flows(flow_dict)
            routes = self.tbrgs.find_routes(
                origin=self.origin, destination=self.dest, k=self.k)

            for r in routes:
                raw_s = r['total_time_seconds'] * mult
                mins  = int(raw_s // 60)
                secs  = int(raw_s % 60)
                r['total_time_str'] = f"{mins} min {secs} sec"
                r['total_time_seconds'] = raw_s

            self.done.emit(routes, flow_dict)
        except Exception as e:
            self.error.emit(str(e))

# ── Map Widget ────────────────────────────────────────────────────────────────
class MapWidget(QWidget):
    site_clicked = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.routes       = []        # list of route dicts
        self.active_idx   = 0
        self.flow_dict    = {}        # site_id → flow veh/hr
        self.PAD          = 50
        self.setMouseTracking(True)
        self._hovered     = None
        self._anim_offset = 0
        self._anim_dots   = []       # animated traffic dots
        self.show_heatmap = False   # heatmap overlay toggle
        self.light_mode   = False   # light/dark theme

        lats = [v[0] for v in SITES.values()]
        lons = [v[1] for v in SITES.values()]
        self.min_lat, self.max_lat = min(lats), max(lats)
        self.min_lon, self.max_lon = min(lons), max(lons)

        # Animation timer
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def to_xy(self, lat, lon):
        W, H = self.width(), self.height()
        x = self.PAD + (lon - self.min_lon)/(self.max_lon - self.min_lon) * (W - 2*self.PAD)
        y = self.PAD + (self.max_lat - lat)/(self.max_lat - self.min_lat) * (H - 2*self.PAD)
        return QPointF(x, y)

    def set_routes(self, routes, flow_dict=None):
        self.routes     = routes
        self.active_idx = 0
        if flow_dict:
            self.flow_dict = flow_dict
        self._spawn_dots()
        self.update()

    def set_active(self, idx):
        self.active_idx = idx
        self.update()

    def clear(self):
        self.routes     = []
        self.flow_dict  = {}
        self._anim_dots = []
        self.update()

    def _flow_color(self, flow):
        """Green/amber/red based on flow veh/hr"""
        if flow < 400:   return QColor("#10b981")   # green — light
        if flow < 900:   return QColor("#f59e0b")   # amber — moderate
        return                  QColor("#ef4444")   # red   — heavy

    def _spawn_dots(self):
        """Create animated traffic dots along roads"""
        self._anim_dots = []
        for a_id, b_id in ROADS[:20]:  # limit for performance
            if a_id in SITES and b_id in SITES:
                self._anim_dots.append({
                    'a': a_id, 'b': b_id,
                    't': random.random(),
                    'speed': 0.003 + random.random() * 0.004,
                })

    def _tick(self):
        for dot in self._anim_dots:
            dot['t'] = (dot['t'] + dot['speed']) % 1.0
        self.update()

    def mouseMoveEvent(self, event):
        pos  = event.pos()
        best = None
        best_d = 16
        for sid, (lat, lon, name) in SITES.items():
            p = self.to_xy(lat, lon)
            d = math.hypot(pos.x()-p.x(), pos.y()-p.y())
            if d < best_d:
                best_d = d
                best = (sid, name, p)
        if best != self._hovered:
            self._hovered = best
            self.update()

    def mousePressEvent(self, event):
        if self._hovered:
            self.site_clicked.emit(self._hovered[0])

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        W, H = self.width(), self.height()

        # ── Background ──
        if self.light_mode:
            # Clean light grey base
            p.fillRect(0, 0, W, H, QColor("#F0F2F5"))

            # Subtle green zone overlays
            for cx, cy, r, col in [
                (W*.3, H*.4, W*.2, QColor(134,191,131,35)),
                (W*.7, H*.6, W*.15, QColor(134,191,131,28)),
                (W*.15, H*.2, W*.12, QColor(134,191,131,22)),
            ]:
                g = QRadialGradient(cx, cy, r)
                g.setColorAt(0, col); g.setColorAt(1, Qt.transparent)
                p.fillRect(0, 0, W, H, QBrush(g))

            # Clean light grid
            p.setPen(QPen(QColor(180,190,200,60), 1))
            for x in range(0, W, 30): p.drawLine(x, 0, x, H)
            for y in range(0, H, 30): p.drawLine(0, y, W, y)

            # Block fills — light blue-grey
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(210,218,228,25)))
            block_w, block_h = 88, 58
            for bx in range(20, W-block_w, block_w+32):
                for by in range(20, H-block_h, block_h+32):
                    p.drawRoundedRect(QRectF(bx, by, block_w, block_h), 4, 4)
        else:
            p.fillRect(0, 0, W, H, QColor("#0d1117"))
            # Dark ambient glows
            for cx, cy, col in [
                (W*.5,  H*.1,  QColor(139,92,246,30)),
                (W*.85, H*.75, QColor(16,185,129,22)),
                (W*.15, H*.8,  QColor(59,130,246,18)),
            ]:
                g = QRadialGradient(cx, cy, W*.35)
                g.setColorAt(0, col); g.setColorAt(1, Qt.transparent)
                p.fillRect(0, 0, W, H, QBrush(g))

            # Dark grid
            p.setPen(QPen(QColor(255,255,255,8), 1))
            for x in range(0, W, 30): p.drawLine(x, 0, x, H)
            for y in range(0, H, 30): p.drawLine(0, y, W, y)

        # ── Heatmap overlay ──
        if self.show_heatmap and self.flow_dict:
            for sid, (lat, lon, _name) in SITES.items():
                flow = self.flow_dict.get(sid, 0)
                pt = self.to_xy(lat, lon)
                # Radius scales with flow
                radius = 30 + (flow / 2000) * 60
                if flow < 400:
                    hc = QColor(16, 185, 129, 60)
                elif flow < 900:
                    hc = QColor(245, 158, 11, 70)
                else:
                    hc = QColor(239, 68, 68, 80)
                grad = QRadialGradient(pt, radius)
                grad.setColorAt(0, hc)
                grad.setColorAt(1, Qt.transparent)
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawEllipse(pt, radius, radius)

        # ── Roads ──
        for a_id, b_id in ROADS:
            if a_id not in SITES or b_id not in SITES: continue
            a = self.to_xy(*SITES[a_id][:2])
            b = self.to_xy(*SITES[b_id][:2])
            flow = self.flow_dict.get(a_id, 300)
            if self.light_mode:
                # Draw road casing (shadow) then road surface
                casing = QColor(180,165,145,120)
                p.setPen(QPen(casing, 5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(a, b)
                # Road surface — clean white
                road_surf = QColor("#FFFFFF")
                p.setPen(QPen(road_surf, 3, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(a, b)
                # Traffic colour overlay on top (dashed, subtle)
                traffic_col = self._flow_color(flow)
                traffic_col.setAlpha(100)
                p.setPen(QPen(traffic_col, 1.5, Qt.DashLine, Qt.RoundCap))
                p.drawLine(a, b)
            else:
                road_col = self._flow_color(flow)
                road_col.setAlpha(60)
                p.setPen(QPen(road_col, 2.5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(a, b)

        # ── Animated traffic dots ──
        for dot in self._anim_dots:
            if dot['a'] not in SITES or dot['b'] not in SITES: continue
            pa = self.to_xy(*SITES[dot['a']][:2])
            pb = self.to_xy(*SITES[dot['b']][:2])
            t  = dot['t']
            x  = pa.x() + (pb.x()-pa.x()) * t
            y  = pa.y() + (pb.y()-pa.y()) * t
            flow = self.flow_dict.get(dot['a'], 300)
            col  = self._flow_color(flow)
            col.setAlpha(220 if self.light_mode else 180)
            # White halo for light mode legibility
            if self.light_mode:
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(QColor(255,255,255,200)))
                p.drawEllipse(QPointF(x, y), 4.5, 4.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(x, y), 3, 3)

        # ── All 5 routes ──
        for ri, route in enumerate(self.routes):
            if ri == self.active_idx: continue
            pts = [self.to_xy(*SITES[sid][:2]) for sid in route['path'] if sid in SITES]
            if len(pts) < 2: continue
            color = ROUTE_COLORS[ri % len(ROUTE_COLORS)]
            dim = QColor(color)
            dim.setAlpha(90 if self.light_mode else 70)
            # Dashed line (spec: "route line dashed so street grid stays readable")
            pen = QPen(dim, 2, Qt.DashLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            for i in range(len(pts)-1):
                p.drawLine(pts[i], pts[i+1])
            mid = pts[len(pts)//2]
            # Route label pill (light mode: white halo)
            if self.light_mode:
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(QColor(255,255,255,220)))
                p.drawRoundedRect(QRectF(mid.x()+3, mid.y()-13, 18, 14), 4, 4)
            dim.setAlpha(200)
            p.setPen(QPen(dim))
            p.setFont(QFont("Arial", 8, QFont.Bold))
            p.drawText(QPointF(mid.x()+6, mid.y()-2), f"#{ri+1}")

        # Draw active route
        if self.routes and self.active_idx < len(self.routes):
            route = self.routes[self.active_idx]
            pts = [self.to_xy(*SITES[sid][:2]) for sid in route['path'] if sid in SITES]
            color = ROUTE_COLORS[self.active_idx % len(ROUTE_COLORS)]

            if len(pts) >= 2:
                if self.light_mode:
                    # Light mode: white casing under route, then dashed colour line
                    p.setPen(QPen(QColor(255,255,255,240), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    for i in range(len(pts)-1): p.drawLine(pts[i], pts[i+1])
                    p.setPen(QPen(color, 3.5, Qt.DashLine, Qt.RoundCap, Qt.RoundJoin))
                    for i in range(len(pts)-1): p.drawLine(pts[i], pts[i+1])
                else:
                    # Dark mode: glow + solid line
                    for w, a in [(8,25),(5,60)]:
                        gc = QColor(color); gc.setAlpha(a)
                        p.setPen(QPen(gc, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        for i in range(len(pts)-1): p.drawLine(pts[i], pts[i+1])
                    p.setPen(QPen(color, 3.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    for i in range(len(pts)-1): p.drawLine(pts[i], pts[i+1])

                # Stop markers — white halos (spec) for legibility
                for i, sid in enumerate(route['path']):
                    if sid not in SITES: continue
                    pt = self.to_xy(*SITES[sid][:2])
                    is_o = (i == 0)
                    is_d = (i == len(route['path'])-1)
                    if is_o or is_d:
                        # Teal = origin (current pos), Coral = destination (target)
                        rc = QColor("#0d9488") if is_o else QColor("#f97316")
                        # White halo
                        p.setPen(Qt.NoPen)
                        p.setBrush(QBrush(Qt.white))
                        p.drawEllipse(pt, 10, 10)
                        # Colour fill
                        p.setBrush(QBrush(rc))
                        p.drawEllipse(pt, 7, 7)
                        # White centre dot
                        p.setBrush(QBrush(Qt.white))
                        p.drawEllipse(pt, 3, 3)
                        # Label next to pin
                        p.setPen(QPen(QColor("#1f2328") if self.light_mode else QColor("#e6edf3")))
                        p.setFont(QFont("Arial", 8, QFont.Bold))
                        p.drawText(QPointF(pt.x()+13, pt.y()+4),
                                   "Start" if is_o else "End")
                    else:
                        # Intermediate — small white-haloed dot
                        p.setPen(Qt.NoPen)
                        p.setBrush(QBrush(Qt.white))
                        p.drawEllipse(pt, 5, 5)
                        sc = QColor(color)
                        p.setBrush(QBrush(sc))
                        p.drawEllipse(pt, 3.5, 3.5)

        # ── All site dots (background) ──
        dot_col = QColor(0,0,0,50) if self.light_mode else QColor(255,255,255,40)
        for sid, (lat, lon, name) in SITES.items():
            on_active = self.routes and sid in self.routes[self.active_idx]['path']
            if on_active: continue
            pt = self.to_xy(lat, lon)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(dot_col))
            p.drawEllipse(pt, 3, 3)

        # ── Street name labels ──
        p.setFont(QFont("Arial", 7))
        for sid, (lat, lon, name) in SITES.items():
            pt = self.to_xy(lat, lon)
            on_route = any(sid in r['path'] for r in self.routes)
            if self.light_mode:
                col = QColor("#1a1a2e") if on_route else QColor(80,90,105,110)
            else:
                col = QColor("#c9d1d9") if on_route else QColor(255,255,255,60)
            p.setPen(QPen(col))
            short = name.split("/")[0].strip() if "/" in name else name[:12]
            p.drawText(QPointF(pt.x()+6, pt.y()-4), short)

        # ── Traffic legend ──
        legend_x, legend_y = W-155, 14
        leg_bg = QColor(255,255,255,220) if self.light_mode else QColor(0,0,0,100)
        leg_txt = QColor("#1a1a2e") if self.light_mode else QColor(200,200,200,200)
        p.setBrush(QBrush(leg_bg))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(legend_x-8, legend_y-4, 148, 72), 6, 6)
        p.setFont(QFont("Arial", 9))
        for i, (label, col) in enumerate([
            ("Light traffic",    QColor("#10b981")),
            ("Moderate traffic", QColor("#f59e0b")),
            ("Heavy traffic",    QColor("#ef4444")),
        ]):
            y = legend_y + i*22
            p.setPen(Qt.NoPen); p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(legend_x, y+5), 5, 5)
            p.setPen(QPen(leg_txt))
            p.drawText(QPointF(legend_x+13, y+10), label)

        # ── Route colour legend ──
        if self.routes:
            lx, ly = 14, H - len(self.routes)*22 - 16
            leg_h = len(self.routes)*22 + 10
            # Frosted glass background (spec: glassmorphism variant)
            if self.light_mode:
                p.setBrush(QBrush(QColor(255,255,255,200)))
                p.setPen(QPen(QColor(0,0,0,20), 1))
            else:
                p.setBrush(QBrush(QColor(0,0,0,120)))
                p.setPen(QPen(QColor(255,255,255,20), 1))
            p.drawRoundedRect(QRectF(lx-6, ly-6, 190, leg_h), 8, 8)

            for i, route in enumerate(self.routes):
                col = ROUTE_COLORS[i % len(ROUTE_COLORS)]
                y = ly + i*22
                is_act = (i == self.active_idx)
                if is_act:
                    p.setPen(Qt.NoPen); p.setBrush(QBrush(col))
                    p.drawEllipse(QPointF(lx+4, y+7), 6, 6)
                    p.setBrush(QBrush(Qt.white))
                    p.drawEllipse(QPointF(lx+4, y+7), 2.5, 2.5)
                else:
                    p.setPen(QPen(col, 1.5)); p.setBrush(Qt.NoBrush)
                    p.drawEllipse(QPointF(lx+4, y+7), 5, 5)
                txt_col = QColor("#1f2328") if self.light_mode else QColor(200,200,200,180 if is_act else 100)
                p.setPen(QPen(txt_col))
                p.setFont(QFont("Arial", 9 if is_act else 8,
                                QFont.Bold if is_act else QFont.Normal))
                p.drawText(QPointF(lx+16, y+12),
                           f"Route {i+1}: {route['total_time_str']}")

        # ── Hover tooltip ──
        if self._hovered:
            sid, name, pt = self._hovered
            flow = self.flow_dict.get(sid, 0)
            txt  = f"Site {sid}: {name}"
            if flow > 0:
                fc = "Light" if flow < 400 else "Moderate" if flow < 900 else "Heavy"
                txt += f"\nFlow: {flow:.0f} veh/hr ({fc})"
            font = QFont("Arial", 10)
            p.setFont(font)
            fm   = QFontMetrics(font)
            lines = txt.split("\n")
            tw   = max(fm.horizontalAdvance(l) for l in lines)
            th   = fm.height() * len(lines)
            tx   = min(pt.x()+12, W-tw-16)
            ty   = max(pt.y()-10, th+10)
            tip_bg  = QColor(255,255,255,245) if self.light_mode else QColor(10,8,30,220)
            tip_bdr = QColor(99,102,241,80) if self.light_mode else QColor(255,255,255,40)
            tip_txt = QColor("#1a1a2e") if self.light_mode else QColor("#e6edf3")
            p.setBrush(QBrush(tip_bg))
            p.setPen(QPen(tip_bdr, 1))
            p.drawRoundedRect(QRectF(tx-6, ty-th-4, tw+12, th+10), 6, 6)
            p.setPen(QPen(tip_txt))
            for i, line in enumerate(lines):
                p.drawText(QPointF(tx, ty - (len(lines)-1-i)*fm.height()), line)

        p.end()

# ── Route Card ────────────────────────────────────────────────────────────────
class NavigationDialog(QDialog):
    def __init__(self, origin_id, dest_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Start Journey")
        self.setFixedSize(300, 240)
        self.setModal(True)
        self.setStyleSheet("QDialog{background:#161b22;} QLabel{color:#e6edf3;background:transparent;}")

        o = SITES.get(origin_id)
        d = SITES.get(dest_id)
        if not o or not d:
            return

        olat, olon = o[0], o[1]
        dlat, dlon = d[0], d[1]

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(8)

        title = QLabel("Start Navigation")
        title.setFont(QFont("Arial", 13, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        lay.addWidget(title)

        sub = QLabel(f"{o[2].split('/')[0].strip()}  →  {d[2].split('/')[0].strip()}")
        sub.setAlignment(Qt.AlignCenter)
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#7d8590; font-size:10px;")
        lay.addWidget(sub)
        lay.addSpacing(4)

        self._status_lbl = title

        def open_url(url):
            QDesktopServices.openUrl(QUrl(url))
            self._status_lbl.setText("Opening navigation app...")

        gmaps = f"https://www.google.com/maps/dir/?api=1&origin={olat},{olon}&destination={dlat},{dlon}&travelmode=driving"
        btn_gm = QPushButton("Google Maps")
        btn_gm.setFixedHeight(40)
        btn_gm.setStyleSheet("QPushButton{background:#1A73E8;color:white;border:none;border-radius:8px;font-size:12px;font-weight:700;}QPushButton:hover{background:#1967D2;}")
        btn_gm.clicked.connect(lambda: open_url(gmaps))
        lay.addWidget(btn_gm)

        apple = f"http://maps.apple.com/?saddr={olat},{olon}&daddr={dlat},{dlon}&dirflg=d"
        btn_am = QPushButton("Apple Maps")
        btn_am.setFixedHeight(40)
        btn_am.setStyleSheet("QPushButton{background:#2d333b;color:#e6edf3;border:1px solid #444c56;border-radius:8px;font-size:12px;font-weight:700;}QPushButton:hover{background:#373e47;}")
        btn_am.clicked.connect(lambda: open_url(apple))
        lay.addWidget(btn_am)

        waze = f"https://waze.com/ul?ll={dlat},{dlon}&navigate=yes&zoom=17"
        btn_wz = QPushButton("Waze")
        btn_wz.setFixedHeight(40)
        btn_wz.setStyleSheet("QPushButton{background:#33CCFF;color:#0d1117;border:none;border-radius:8px;font-size:12px;font-weight:700;}QPushButton:hover{background:#00B8E6;}")
        btn_wz.clicked.connect(lambda: open_url(waze))
        lay.addWidget(btn_wz)

        btn_close = QPushButton("Close")
        btn_close.setFixedHeight(28)
        btn_close.setStyleSheet("QPushButton{background:transparent;color:#7d8590;border:none;font-size:11px;}QPushButton:hover{color:#c9d1d9;}")
        btn_close.clicked.connect(self.accept)
        lay.addWidget(btn_close)


class RouteCard(QFrame):
    selected = pyqtSignal(int)

    def __init__(self, route, index):
        super().__init__()
        self.index      = index
        self._active    = False
        self.light_mode = False
        self.color      = ROUTE_COLORS[index % len(ROUTE_COLORS)]
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(120)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(5)

        # Header row
        top = QHBoxLayout()
        # Colour dot
        dot_lbl = QLabel("●")
        dot_lbl.setStyleSheet(f"color:{self.color.name()};font-size:14px;background:transparent;")
        rank_lbl = QLabel(f"Route {index+1}")
        rank_lbl.setStyleSheet("color:#7d8590;font-size:10px;background:transparent;font-weight:600;letter-spacing:1px;")
        time_lbl = QLabel(route['total_time_str'])
        time_lbl.setStyleSheet(f"color:{'#34d399' if index==0 else '#e6edf3'};font-size:16px;font-weight:700;background:transparent;")
        hops_lbl = QLabel(f"{len(route['path'])} stops")
        hops_lbl.setStyleSheet("color:#7d8590;font-size:10px;background:transparent;")
        top.addWidget(dot_lbl)
        top.addWidget(rank_lbl)
        top.addSpacing(8)
        top.addWidget(time_lbl)
        top.addWidget(hops_lbl)
        top.addStretch()
        if index == 0:
            badge = QLabel("★ FASTEST")
            badge.setStyleSheet("color:#10b981;background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.3);border-radius:10px;padding:2px 8px;font-size:9px;")
            top.addWidget(badge)
        lay.addLayout(top)

        # Path pills (scrollable horizontally)
        pills = QHBoxLayout()
        pills.setSpacing(3)
        for i, sid in enumerate(route['path'][:10]):
            pill = QLabel(str(sid))
            pill.setStyleSheet(f"color:{self.color.name()};background:rgba({self.color.red()},{self.color.green()},{self.color.blue()},30);border:1px solid rgba({self.color.red()},{self.color.green()},{self.color.blue()},80);border-radius:3px;padding:1px 5px;font-size:9px;")
            pills.addWidget(pill)
            if i < len(route['path'][:10])-1:
                arr = QLabel("›")
                arr.setStyleSheet("color:#30363d;font-size:9px;background:transparent;")
                pills.addWidget(arr)
        if len(route['path']) > 10:
            more = QLabel(f"+{len(route['path'])-10} more")
            more.setStyleSheet("color:#7d8590;font-size:9px;background:transparent;")
            pills.addWidget(more)
        pills.addStretch()
        lay.addLayout(pills)

        # From / To
        if route.get('locations') and len(route['locations']) >= 2:
            from_l = QLabel(f"🏁 {route['locations'][0]}")
            from_l.setStyleSheet("color:#7d8590;font-size:10px;background:transparent;")
            from_l.setWordWrap(True)
            to_l = QLabel(f"🎯 {route['locations'][-1]}")
            to_l.setStyleSheet("color:#7d8590;font-size:10px;background:transparent;")
            to_l.setWordWrap(True)
            lay.addWidget(from_l)
            lay.addWidget(to_l)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background:rgba(255,255,255,0.06);max-height:1px;")
        lay.addWidget(sep)

        nav_btn = QPushButton("Start Journey")
        nav_btn.setFixedHeight(28)
        nav_btn.setStyleSheet(
            "QPushButton{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 #2563EB,stop:1 #059669);color:white;border:none;"
            "border-radius:6px;font-size:11px;font-weight:700;}"
            "QPushButton:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 #3B82F6,stop:1 #10B981);}")
        nav_btn.setProperty("origin_id", route['path'][0] if route.get('path') else 0)
        nav_btn.setProperty("dest_id",   route['path'][-1] if route.get('path') else 0)
        nav_btn.clicked.connect(self._on_start_journey)
        lay.addWidget(nav_btn)
        self._update_style()

    def _on_start_journey(self):
        btn = self.sender()
        dlg = NavigationDialog(btn.property("origin_id"), btn.property("dest_id"), self)
        dlg.exec_()

    def _update_style(self):
        c = self.color
        if self._active:
            self.setStyleSheet(f"""
                QFrame {{
                    background:rgba({c.red()},{c.green()},{c.blue()},{'50' if self.light_mode else '25'});
                    border:1px solid rgba({c.red()},{c.green()},{c.blue()},180);
                    border-left:4px solid {c.name()};
                    border-radius:10px;
                }}
            """)
        else:
            if self.light_mode:
                self.setStyleSheet("""
                    QFrame {
                        background:rgba(0,0,0,0.03);
                        border:1px solid #d0d7de;
                        border-radius:10px;
                    }
                    QFrame:hover { background:rgba(0,0,0,0.06); border-color:#8b5cf6; }
                """)
            else:
                self.setStyleSheet("""
                    QFrame {
                        background:rgba(255,255,255,0.04);
                        border:1px solid #30363d;
                        border-radius:10px;
                    }
                    QFrame:hover { background:rgba(255,255,255,0.07); border-color:#484f58; }
                """)

    def set_active(self, v):
        self._active = v
        self._update_style()

    def mousePressEvent(self, _):
        self.selected.emit(self.index)

# ── Main Window ───────────────────────────────────────────────────────────────
class TBRGSApp(QMainWindow):
    _sys_ready = pyqtSignal()
    _status_sig = pyqtSignal(str, str)   # message, color

    def __init__(self):
        super().__init__()
        self.tbrgs   = None
        self.routes  = []
        self.cards   = []
        self.worker  = None
        self.ml_model  = None
        self.ml_scaler = None
        self._models   = {}
        self._light_mode = False
        self.setWindowTitle("TBRGS — Traffic-Based Route Guidance System")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 850)
        self._apply_palette()
        self._build_ui()
        self._sys_ready.connect(self._on_ready)
        self._status_sig.connect(self._set_status)
        threading.Thread(target=self._boot, daemon=True).start()

    DARK_SS = (
        "QMainWindow,QWidget{background:#0d1117;color:#e6edf3;font-family:Arial;}"
        "QScrollArea{border:none;background:transparent;}"
        "QScrollBar:vertical{background:#161b22;width:5px;border-radius:2px;}"
        "QScrollBar::handle:vertical{background:#30363d;border-radius:2px;min-height:20px;}"
        "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
        "QLabel{background:transparent;}"
        "QDateTimeEdit{background:#21262d;color:#e6edf3;border:1px solid #30363d;"
        "border-radius:8px;padding:6px 10px;font-size:12px;}"
    )

    LIGHT_SS = (
        "QMainWindow,QWidget{background:#F0F2F5;color:#1a1a2e;font-family:Arial;}"
        "QScrollArea{border:none;background:transparent;}"
        "QScrollBar:vertical{background:#E2E5EA;width:5px;border-radius:2px;}"
        "QScrollBar::handle:vertical{background:#B0B8C4;border-radius:2px;min-height:20px;}"
        "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
        "QLabel{background:transparent;color:#1a1a2e;}"
        "QFrame{background:transparent;}"
        "QDateTimeEdit{background:#FFFFFF;color:#1a1a2e;border:1px solid #D1D9E0;"
        "border-radius:8px;padding:6px 10px;font-size:12px;}"
        "QComboBox{background:#FFFFFF;color:#1a1a2e;border:1px solid #D1D9E0;"
        "border-radius:8px;padding:8px 12px;font-size:13px;}"
        "QComboBox::drop-down{border:none;width:20px;}"
        "QComboBox QAbstractItemView{background:#ede7db;color:#3d3530;"
        "border:1px solid #c4b8a8;selection-background-color:#8b5cf6;selection-color:white;}"
    )

    def _apply_palette(self):
        pal = QPalette()
        pal.setColor(QPalette.Window,      QColor("#0d1117"))
        pal.setColor(QPalette.WindowText,  QColor("#e6edf3"))
        pal.setColor(QPalette.Base,        QColor("#161b22"))
        pal.setColor(QPalette.Text,        QColor("#e6edf3"))
        pal.setColor(QPalette.Button,      QColor("#21262d"))
        pal.setColor(QPalette.ButtonText,  QColor("#e6edf3"))
        pal.setColor(QPalette.Highlight,   QColor("#8b5cf6"))
        pal.setColor(QPalette.HighlightedText, Qt.white)
        QApplication.setPalette(pal)
        self.setStyleSheet("""
            QMainWindow,QWidget{background:#0d1117;color:#e6edf3;font-family:Arial;}
            QScrollArea{border:none;background:transparent;}
            QScrollBar:vertical{background:#161b22;width:5px;border-radius:2px;}
            QScrollBar::handle:vertical{background:#30363d;border-radius:2px;min-height:20px;}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
            QDateTimeEdit{background:#21262d;color:#e6edf3;border:1px solid #30363d;
                border-radius:8px;padding:6px 10px;font-size:12px;}
            QDateTimeEdit:focus{border-color:#8b5cf6;}
        """)

    def _build_ui(self):
        cw = QWidget(); self.setCentralWidget(cw)
        ml = QHBoxLayout(cw); ml.setContentsMargins(0,0,0,0); ml.setSpacing(0)

        # ── SIDEBAR ──────────────────────────────────────────────────────────
        sb = QWidget(); sb.setFixedWidth(300)
        sb.setStyleSheet("background:#161b22;border-right:1px solid #30363d;")
        sl = QVBoxLayout(sb); sl.setContentsMargins(16,16,16,16); sl.setSpacing(10)

        # Logo
        lr = QHBoxLayout()
        li = QLabel("🚦"); li.setFixedSize(36,36); li.setAlignment(Qt.AlignCenter)
        li.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #8b5cf6,stop:1 #10b981);border-radius:9px;font-size:18px;")
        lt = QVBoxLayout(); lt.setSpacing(0)
        lt.addWidget(self._lbl("TBRGS",17,"#e6edf3",True))
        lt.addWidget(self._lbl("Boroondara Route Guidance",10,"#7d8590"))
        lr.addWidget(li); lr.addLayout(lt); lr.addStretch()
        sl.addLayout(lr)
        sl.addWidget(self._div())

        # Origin
        sl.addWidget(self._lbl("ORIGIN",10,"#7d8590"))
        self.orig_cb = self._combo(["Loading..."]); self.orig_cb.setEnabled(False)
        sl.addWidget(self.orig_cb)
        sw = QPushButton("⇅  SWAP ORIGIN / DESTINATION")
        sw.setStyleSheet("QPushButton{background:transparent;color:#8b5cf6;border:1px dashed #30363d;border-radius:8px;padding:7px;font-size:11px;}QPushButton:hover{border-color:#8b5cf6;background:rgba(139,92,246,0.1);}")
        sw.clicked.connect(self._swap)
        sl.addWidget(sw)
        sl.addWidget(self._lbl("DESTINATION",10,"#7d8590"))
        self.dest_cb = self._combo(["Loading..."]); self.dest_cb.setEnabled(False)
        sl.addWidget(self.dest_cb)
        sl.addWidget(self._div())

        # Date & Time picker
        sl.addWidget(self._lbl("DATE & TIME",10,"#7d8590"))
        self.dt_edit = QDateTimeEdit()
        self.dt_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self.dt_edit.setDisplayFormat("dd/MM/yyyy  hh:mm")
        self.dt_edit.setCalendarPopup(True)
        self.dt_edit.setMinimumDateTime(QDateTime.currentDateTime())
        sl.addWidget(self.dt_edit)

        # Quick time presets
        sl.addWidget(self._lbl("QUICK PRESETS",10,"#7d8590"))
        tg = QGridLayout(); tg.setSpacing(5)
        self._time_btns = []
        presets = [("Now","now"),("Morning\n08:00","08"),("Midday\n12:00","12"),
                   ("Evening\n17:00","17"),("Night\n20:00","20"),("Late\n23:00","23")]
        for i,(lbl,code) in enumerate(presets):
            btn = QPushButton(lbl); btn.setFixedHeight(40)
            btn.setCheckable(True); btn.setChecked(code=="now")
            btn.setProperty("code",code)
            btn.clicked.connect(lambda _,c=code,b=btn:self._preset(c,b))
            btn.setStyleSheet("""
                QPushButton{background:rgba(255,255,255,0.05);color:#c9d1d9;
                  border:1px solid #30363d;border-radius:7px;font-size:9px;}
                QPushButton:checked{background:rgba(139,92,246,0.2);border-color:#8b5cf6;color:#e6edf3;}
                QPushButton:hover{border-color:#484f58;}
            """)
            tg.addWidget(btn,i//3,i%3)
            self._time_btns.append(btn)
        sl.addLayout(tg)
        sl.addWidget(self._div())

        # Metrics
        sl.addWidget(self._lbl("ROUTE METRICS",10,"#7d8590"))
        mg = QHBoxLayout(); mg.setSpacing(8)
        for attr,lbl,col in [("_eta_lbl","Fastest ETA","#a78bfa"),("_cnt_lbl","Routes Found","#34d399")]:
            f = QFrame(); f.setStyleSheet("QFrame{background:rgba(255,255,255,0.05);border:1px solid #30363d;border-radius:10px;}")
            fl = QVBoxLayout(f); fl.setContentsMargins(10,10,10,10); fl.setSpacing(2)
            v = QLabel("—"); v.setAlignment(Qt.AlignCenter)
            v.setStyleSheet(f"color:{col};font-size:18px;font-weight:700;background:transparent;font-style:italic;")
            l = QLabel(lbl); l.setAlignment(Qt.AlignCenter)
            l.setStyleSheet("color:#7d8590;font-size:9px;text-transform:uppercase;letter-spacing:1px;background:transparent;")
            fl.addWidget(v); fl.addWidget(l)
            setattr(self,attr,v)
            mg.addWidget(f)
        sl.addLayout(mg)
        sl.addWidget(self._div())

        # K selector
        sl.addWidget(self._lbl("NUMBER OF ROUTES",10,"#7d8590"))
        kr = QHBoxLayout(); kr.setSpacing(5); self._k=5; self._k_btns=[]
        for k in [1,3,5]:
            btn = QPushButton(str(k)); btn.setCheckable(True); btn.setChecked(k==5)
            btn.setFixedHeight(34)
            btn.clicked.connect(lambda _,kk=k,b=btn:self._pick_k(kk,b))
            btn.setStyleSheet("""
                QPushButton{background:rgba(255,255,255,0.05);color:#7d8590;
                  border:1px solid #30363d;border-radius:8px;font-size:13px;font-weight:700;}
                QPushButton:checked{background:rgba(139,92,246,0.15);border-color:#8b5cf6;color:#a78bfa;}
                QPushButton:hover{border-color:#484f58;}
            """)
            kr.addWidget(btn); self._k_btns.append(btn)
        sl.addLayout(kr)

        sl.addStretch()

        # ML model selector
        sl.addWidget(self._lbl("ML MODEL", 9, "#7d8590"))
        self._model_combo = QComboBox()
        self._model_combo.addItem("Loading models...")
        self._model_combo.setEnabled(False)
        sl.addWidget(self._model_combo)

        # Weather selector
        sl.addWidget(self._div())
        sl.addWidget(self._lbl("WEATHER CONDITIONS",10,"#7d8590"))
        self._weather_combo = QComboBox()
        self._weather_combo.addItems(["☀️  Clear — Normal", "🌤️  Partly Cloudy — ×1.05",
                                       "🌧️  Rain — ×1.20", "🌩️  Storm — ×1.40", "🌫️  Fog — ×1.15"])
        self._weather_combo.setStyleSheet("""
            QComboBox{background:#21262d;color:#e6edf3;border:1px solid #30363d;
              border-radius:8px;padding:7px 12px;font-size:12px;}
            QComboBox:focus{border-color:#8b5cf6;}
            QComboBox::drop-down{border:none;width:20px;}
            QComboBox QAbstractItemView{background:#21262d;color:#e6edf3;
              border:1px solid #30363d;selection-background-color:#8b5cf6;}
        """)
        sl.addWidget(self._weather_combo)

        # Heatmap toggle + Export
        btn_row = QHBoxLayout()
        self._heatmap_btn = QPushButton("🔥 Heatmap")
        self._heatmap_btn.setCheckable(True)
        self._heatmap_btn.setFixedHeight(34)
        self._heatmap_btn.clicked.connect(self._toggle_heatmap)
        self._heatmap_btn.setStyleSheet("""
            QPushButton{background:rgba(255,255,255,0.05);color:#7d8590;
              border:1px solid #30363d;border-radius:8px;font-size:11px;}
            QPushButton:checked{background:rgba(239,68,68,0.2);border-color:#ef4444;color:#ef4444;}
            QPushButton:hover{border-color:#484f58;}
        """)
        self._export_btn = QPushButton("💾 Export")
        self._export_btn.setFixedHeight(34)
        self._export_btn.setEnabled(False)
        self._export_btn.clicked.connect(self._export_route)
        self._export_btn.setStyleSheet("""
            QPushButton{background:rgba(255,255,255,0.05);color:#7d8590;
              border:1px solid #30363d;border-radius:8px;font-size:11px;}
            QPushButton:hover{border-color:#484f58;color:#e6edf3;}
            QPushButton:disabled{opacity:0.4;}
        """)
        btn_row.addWidget(self._heatmap_btn)
        btn_row.addWidget(self._export_btn)
        sl.addLayout(btn_row)

        # Search button
        self.search_btn = QPushButton("✦  Find Routes")
        self.search_btn.setEnabled(False)
        self.search_btn.setFixedHeight(46)
        self.search_btn.clicked.connect(self._search)
        self.search_btn.setStyleSheet("""
            QPushButton{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #8b5cf6,stop:1 #3b82f6);
              color:white;border:none;border-radius:10px;font-size:14px;font-weight:700;}
            QPushButton:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #9d6eff,stop:1 #4a90f5);}
            QPushButton:disabled{background:#30363d;color:#7d8590;}
        """)
        sl.addWidget(self.search_btn)

        self._status_lbl = self._lbl("Initialising...",10,"#7d8590")
        self._status_lbl.setAlignment(Qt.AlignCenter)
        sl.addWidget(self._status_lbl)

        ml.addWidget(sb)

        # ── MAP ──────────────────────────────────────────────────────────────
        self.map_w = MapWidget()
        self.map_w.site_clicked.connect(self._site_clicked)
        # Map + comparison bar stacked vertically
        map_container = QWidget()
        map_container.setStyleSheet("background:#0d1117;")
        map_vl = QVBoxLayout(map_container)
        map_vl.setContentsMargins(0,0,0,0)
        map_vl.setSpacing(0)

        # Floating top bar with theme toggle (top-right of map area)
        top_bar = QWidget()
        top_bar.setFixedHeight(44)
        top_bar.setStyleSheet("background:transparent;")
        top_bar_l = QHBoxLayout(top_bar)
        top_bar_l.setContentsMargins(12,6,12,6)
        top_bar_l.addStretch()
        # Theme toggle switch
        self._theme_btn = QPushButton()
        self._theme_btn.setFixedSize(80, 32)
        self._theme_btn.setCheckable(True)
        self._theme_btn.clicked.connect(self._toggle_theme)
        self._theme_btn.setText("☀️  Day")
        self._theme_btn.setStyleSheet("""
            QPushButton{
                background:rgba(30,20,60,0.75);
                color:#e6edf3;border:1px solid rgba(255,255,255,0.2);
                border-radius:16px;font-size:11px;font-weight:600;
                padding:0 10px;
            }
            QPushButton:checked{
                background:rgba(245,240,232,0.92);
                color:#1f2328;border:1px solid rgba(0,0,0,0.15);
            }
            QPushButton:hover{border-color:rgba(255,255,255,0.4);}
        """)
        top_bar_l.addWidget(self._theme_btn)
        map_vl.addWidget(top_bar)
        map_vl.addWidget(self.map_w, stretch=1)

        # Route comparison bar
        self._bar_widget = QWidget()
        self._bar_widget.setFixedHeight(54)
        self._bar_widget.setStyleSheet("background:#161b22;border-top:1px solid #30363d;")
        self._bar_layout = QHBoxLayout(self._bar_widget)
        self._bar_layout.setContentsMargins(16,8,16,8)
        self._bar_layout.setSpacing(10)
        bar_lbl = QLabel("ROUTE COMPARISON")
        bar_lbl.setStyleSheet("color:#7d8590;font-size:9px;font-weight:700;letter-spacing:1px;background:transparent;")
        self._bar_layout.addWidget(bar_lbl)
        self._bar_placeholder = QLabel("Search for routes to compare")
        self._bar_placeholder.setStyleSheet("color:#30363d;font-size:10px;background:transparent;")
        self._bar_layout.addWidget(self._bar_placeholder)
        self._bar_layout.addStretch()
        map_vl.addWidget(self._bar_widget)

        ml.addWidget(map_container, stretch=2)

        # ── RESULTS PANEL ────────────────────────────────────────────────────
        rp = QWidget(); rp.setFixedWidth(320)
        rp.setStyleSheet("background:#161b22;border-left:1px solid #30363d;")
        rl = QVBoxLayout(rp); rl.setContentsMargins(0,0,0,0); rl.setSpacing(0)

        rh = QWidget(); rh.setFixedHeight(48)
        rh.setStyleSheet("background:#1c2128;border-bottom:1px solid #30363d;")
        self._results_header = rh
        rhl = QHBoxLayout(rh); rhl.setContentsMargins(16,0,16,0)
        rhl.addWidget(self._lbl("ROUTES",11,"#7d8590",True))
        rhl.addStretch()
        self._rbadge = QLabel(""); self._rbadge.hide()
        self._rbadge.setStyleSheet("color:#a78bfa;background:rgba(139,92,246,0.12);border:1px solid rgba(139,92,246,0.25);border-radius:10px;padding:2px 8px;font-size:10px;")
        rhl.addWidget(self._rbadge)
        rl.addWidget(rh)

        self._scroll = QScrollArea(); self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("background:transparent;border:none;")
        self._cards_w = QWidget(); self._cards_w.setStyleSheet("background:transparent;")
        self._cards_l = QVBoxLayout(self._cards_w)
        self._cards_l.setContentsMargins(10,10,10,10); self._cards_l.setSpacing(8)
        self._cards_l.setAlignment(Qt.AlignTop)
        self._empty = QLabel("🛣️\n\nNo routes yet\n\nSelect origin & destination\nthen click Find Routes")
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setStyleSheet("color:#7d8590;font-size:12px;background:transparent;")
        self._cards_l.addWidget(self._empty)
        self._scroll.setWidget(self._cards_w)
        rl.addWidget(self._scroll)

        ml.addWidget(rp)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _lbl(self, t, sz=11, col="#e6edf3", bold=False):
        l = QLabel(t)
        l.setStyleSheet(f"color:{col};font-size:{sz}px;font-weight:{'700' if bold else '400'};background:transparent;")
        return l

    def _div(self):
        d = QFrame(); d.setFrameShape(QFrame.HLine)
        d.setStyleSheet("color:#30363d;background:#30363d;max-height:1px;"); return d

    def _combo(self, items):
        cb = QComboBox(); cb.addItems(items)
        cb.setStyleSheet("""
            QComboBox{background:#21262d;color:#e6edf3;border:1px solid #30363d;
              border-radius:8px;padding:8px 12px;font-size:13px;}
            QComboBox:focus{border-color:#8b5cf6;}
            QComboBox::drop-down{border:none;width:20px;}
            QComboBox QAbstractItemView{background:#21262d;color:#e6edf3;
              border:1px solid #30363d;selection-background-color:#8b5cf6;}
        """)
        return cb

    # ── Boot ──────────────────────────────────────────────────────────────────
    def _boot(self):
        try:
            self._status_sig.emit("Loading SCATS data...", "#fbbf24")
            from tbrgs import TBRGS
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "data/Scats Data October 2006.xls")
            self.tbrgs = TBRGS(f)
            self._status_sig.emit("Loading ML models...", "#fbbf24")
            try:
                from tensorflow.keras.models import load_model
                import pickle, joblib
                base = os.path.dirname(os.path.abspath(__file__))
                # CNN-LSTM
                mp = os.path.join(base, "saved_models", "CNN-LSTM.keras")
                sp = os.path.join(base, "saved_models", "scaler.pkl")
                if os.path.exists(mp) and os.path.exists(sp):
                    m = load_model(mp)
                    s = pickle.load(open(sp, "rb"))
                    self._models["CNN-LSTM"] = {"model": m, "scaler": s}
                    self.ml_model  = m
                    self.ml_scaler = s
                # LSTM (Aldrin)
                lp = os.path.join(base, "lstm_gru", "models", "data1", "LSTM_best.keras")
                ls = os.path.join(base, "lstm_gru", "scalers", "data1_scaler.joblib")
                if os.path.exists(lp) and os.path.exists(ls):
                    self._models["LSTM"] = {"model": load_model(lp), "scaler": joblib.load(ls)}
                # GRU (Aldrin)
                gp = os.path.join(base, "lstm_gru", "models", "data1", "GRU_best.keras")
                gs = os.path.join(base, "lstm_gru", "scalers", "data1_scaler.joblib")
                if os.path.exists(gp) and os.path.exists(gs):
                    self._models["GRU"] = {"model": load_model(gp), "scaler": joblib.load(gs)}
                names = ", ".join(self._models.keys()) or "none"
                self._status_sig.emit(f"Models loaded: {names}", "#34d399")
            except Exception as me:
                print(f"Model load warning: {me}")
                self._status_sig.emit("Using historical averages", "#fbbf24")
            except Exception as e:
                self._status_sig.emit(f"ML: historical avg (no model)", "#fbbf24")
            self._sys_ready.emit()
        except Exception as e:
            self._status_sig.emit(f"Error: {e}", "#f87171")

    def _on_ready(self):
        sites = self.tbrgs.get_all_sites()
        items = [f"{s} — {self.tbrgs.get_site_name(s)}" for s in sites]
        for cb in [self.orig_cb, self.dest_cb]:
            cb.clear(); cb.addItems(items); cb.setEnabled(True)
        ids = list(sites)
        if 2000 in ids: self.orig_cb.setCurrentIndex(ids.index(2000))
        if 3002 in ids: self.dest_cb.setCurrentIndex(ids.index(3002))
        self.search_btn.setEnabled(True)
        self._model_combo.clear()
        self._model_combo.addItem("Historical Average (no ML)")
        for name in self._models:
            self._model_combo.addItem(name)
        if self._models:
            self._model_combo.setCurrentIndex(1)
        self._model_combo.setEnabled(True)
        self._set_status("✓ System ready", "#34d399")

    def _set_status(self, msg, col="#7d8590"):
        self._status_lbl.setText(msg)
        self._status_lbl.setStyleSheet(f"color:{col};font-size:10px;background:transparent;")

    # ── Controls ──────────────────────────────────────────────────────────────
    def _preset(self, code, btn):
        now = QDateTime.currentDateTime()
        if code == "now":
            dt = now.addSecs(300)
        else:
            h = int(code)
            dt = QDateTime(QDate.currentDate(), QTime(h, 0))
            if dt < now: dt = dt.addDays(1)
        self.dt_edit.setDateTime(dt)
        for b in self._time_btns: b.setChecked(b is btn)

    def _pick_k(self, k, btn):
        self._k = k
        for b in self._k_btns: b.setChecked(b is btn)

    def _swap(self):
        oi = self.orig_cb.currentIndex()
        di = self.dest_cb.currentIndex()
        self.orig_cb.setCurrentIndex(di)
        self.dest_cb.setCurrentIndex(oi)

    def _get_id(self, cb):
        return int(cb.currentText().split(" — ")[0])

    def _site_clicked(self, sid):
        items = [self.orig_cb.itemText(i) for i in range(self.orig_cb.count())]
        for i, item in enumerate(items):
            if item.startswith(str(sid)+" "):
                self.orig_cb.setCurrentIndex(i); break

    # ── Search ────────────────────────────────────────────────────────────────
    def _search(self):
        if not self.tbrgs: return
        origin = self._get_id(self.orig_cb)
        dest   = self._get_id(self.dest_cb)
        if origin == dest:
            self._set_status("⚠ Origin = destination!", "#f87171"); return

        dt   = self.dt_edit.dateTime()
        hour = dt.time().hour()
        slot = (hour * 60 + dt.time().minute()) // 15

        self.search_btn.setEnabled(False)
        self.search_btn.setText("Computing...")
        self._set_status(f"Searching for {dt.toString('ddd dd/MM hh:mm')}...", "#fbbf24")
        self.map_w.clear()
        self._clear_cards()

        # Map future date to day-of-week from Oct 2006 dataset
        # Convert QDate to Python datetime to get day name
        qdate = dt.date()
        import datetime as _dt
        py_date = _dt.date(qdate.year(), qdate.month(), qdate.day())
        day_name = py_date.strftime("%A")  # e.g. "Tuesday"
        self._set_status(
            f"Using {day_name} traffic pattern from Oct 2006 at {dt.toString('hh:mm')}",
            "#fbbf24")

        sel = self._model_combo.currentText()
        sel_model = None
        sel_scaler = None
        if sel in self._models:
            sel_model  = self._models[sel]["model"]
            sel_scaler = self._models[sel]["scaler"]
        self.worker = SearchWorker(
            self.tbrgs, origin, dest, slot, self._k, hour, day_name,
            sel_model, sel_scaler)
        self.worker.done.connect(self._on_done)
        self.worker.error.connect(self._on_err)
        self.worker.start()

    def _on_done(self, routes, flow_dict):
        self.search_btn.setEnabled(True)
        self.search_btn.setText("✦  Find Routes")
        if not routes:
            self._set_status("No routes found", "#f87171"); return
        self.routes = routes
        self._eta_lbl.setText(routes[0]['total_time_str'])
        self._cnt_lbl.setText(str(len(routes)))
        self._rbadge.setText(f"{len(routes)} FOUND"); self._rbadge.show()
        self._set_status(f"✓ Found {len(routes)} routes", "#34d399")
        # Apply weather multiplier to travel times
        wmult = self._get_weather_mult()
        if wmult != 1.0:
            for r in routes:
                raw_s = r['total_time_seconds'] * wmult
                r['total_time_str'] = f"{int(raw_s//60)} min {int(raw_s%60)} sec"
                r['total_time_seconds'] = raw_s
            self._eta_lbl.setText(routes[0]['total_time_str'])

        self.map_w.set_routes(routes, flow_dict)
        self._render_cards(routes)
        self._update_comparison_bar(routes)
        self._export_btn.setEnabled(True)
        self._bar_placeholder.hide()

    def _on_err(self, msg):
        self.search_btn.setEnabled(True)
        self.search_btn.setText("✦  Find Routes")
        self._set_status(f"Error: {msg}", "#f87171")

    def _clear_cards(self):
        for c in self.cards: c.deleteLater()
        self.cards.clear(); self._empty.hide()

    def _render_cards(self, routes):
        self._clear_cards()
        for i, r in enumerate(routes):
            card = RouteCard(r, i)
            card.selected.connect(self._select)
            self._cards_l.addWidget(card)
            self.cards.append(card)
        if self.cards: self.cards[0].set_active(True)

    def _select(self, idx):
        for i, c in enumerate(self.cards): c.set_active(i==idx)
        self.map_w.set_active(idx)
        self._eta_lbl.setText(self.routes[idx]['total_time_str'])

    # ── Theme colours ──────────────────────────────────────────────────────
    DARK_THEME = {
        "bg": "#0d1117", "panel": "#161b22", "border": "#30363d",
        "text": "#e6edf3", "muted": "#7d8590", "input": "#21262d",
        "card": "rgba(255,255,255,0.04)", "map_bg": "#0d1117",
        "grid": "rgba(255,255,255,0.03)", "road_alpha": 60,
    }
    LIGHT_THEME = {
        "bg": "#f6f8fa", "panel": "#ffffff", "border": "#d0d7de",
        "text": "#1f2328", "muted": "#656d76", "input": "#f6f8fa",
        "card": "rgba(0,0,0,0.03)", "map_bg": "#eef1f5",
        "grid": "rgba(0,0,0,0.04)", "road_alpha": 80,
    }

    def _toggle_theme(self):
        try:
            L = self._theme_btn.isChecked()
            self._light_mode = L
            self.map_w.light_mode = L

            self.setStyleSheet(self.LIGHT_SS if L else self.DARK_SS)

            sb = "background:#FFFFFF;border-right:1px solid #D1D9E0;" if L else "background:#161b22;border-right:1px solid #30363d;"
            rp = "background:#FFFFFF;border-left:1px solid #D1D9E0;" if L else "background:#161b22;border-left:1px solid #30363d;"
            rh = "background:#F5F7FA;border-bottom:1px solid #D1D9E0;" if L else "background:#1c2128;border-bottom:1px solid #30363d;"
            br = "background:#F5F7FA;border-top:1px solid #D1D9E0;" if L else "background:#161b22;border-top:1px solid #30363d;"
            mc = "background:#F0F2F5;" if L else "background:#0d1117;"

            try: self.centralWidget().layout().itemAt(0).widget().setStyleSheet(sb)
            except: pass
            try: self.centralWidget().layout().itemAt(1).widget().setStyleSheet(mc)
            except: pass
            try: self.centralWidget().layout().itemAt(2).widget().setStyleSheet(rp)
            except: pass
            if hasattr(self,'_results_header'): self._results_header.setStyleSheet(rh)
            if hasattr(self,'_bar_widget'):     self._bar_widget.setStyleSheet(br)

            if L:
                self._theme_btn.setText("🌙  Night")
                self._theme_btn.setStyleSheet("QPushButton{background:rgba(237,231,219,0.95);color:#3d3530;border:1px solid rgba(0,0,0,0.15);border-radius:16px;font-size:11px;font-weight:600;padding:0 10px;}QPushButton:hover{border-color:rgba(0,0,0,0.3);}")
            else:
                self._theme_btn.setText("☀️  Day")
                self._theme_btn.setStyleSheet("QPushButton{background:rgba(30,20,60,0.75);color:#e6edf3;border:1px solid rgba(255,255,255,0.2);border-radius:16px;font-size:11px;font-weight:600;padding:0 10px;}QPushButton:hover{border-color:rgba(255,255,255,0.4);}")

            self.search_btn.setStyleSheet("QPushButton{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #8b5cf6,stop:1 #3b82f6);color:white;border:none;border-radius:10px;font-size:14px;font-weight:700;}QPushButton:hover{filter:brightness(1.1);}QPushButton:disabled{background:#c4b8a8 if L else #30363d;color:#8a7a6a;}")

            ps = ("QPushButton{background:#F0F2F5;color:#4A5568;border:1px solid #D1D9E0;border-radius:7px;font-size:9px;}QPushButton:checked{background:rgba(99,102,241,0.15);border-color:#6366f1;color:#4338CA;}QPushButton:hover{border-color:#A0AEC0;}" if L else
                  "QPushButton{background:rgba(255,255,255,0.05);color:#c9d1d9;border:1px solid #30363d;border-radius:7px;font-size:9px;}QPushButton:checked{background:rgba(139,92,246,0.2);border-color:#8b5cf6;color:#e6edf3;}")
            for btn in getattr(self,'_time_btns',[]): btn.setStyleSheet(ps)

            ks = ("QPushButton{background:#F0F2F5;color:#4A5568;border:1px solid #D1D9E0;border-radius:8px;font-size:13px;font-weight:700;}QPushButton:checked{background:rgba(99,102,241,0.15);border-color:#6366f1;color:#4338CA;}QPushButton:hover{border-color:#A0AEC0;}" if L else
                  "QPushButton{background:rgba(255,255,255,0.05);color:#7d8590;border:1px solid #30363d;border-radius:8px;font-size:13px;font-weight:700;}QPushButton:checked{background:rgba(139,92,246,0.15);border-color:#8b5cf6;color:#a78bfa;}")
            for btn in getattr(self,'_k_btns',[]): btn.setStyleSheet(ks)

            us = ("QPushButton{background:#F0F2F5;color:#4A5568;border:1px solid #D1D9E0;border-radius:8px;font-size:11px;}QPushButton:hover{border-color:#A0AEC0;color:#1a1a2e;}" if L else
                  "QPushButton{background:rgba(255,255,255,0.05);color:#7d8590;border:1px solid #30363d;border-radius:8px;font-size:11px;}QPushButton:hover{border-color:#484f58;}")
            if hasattr(self,'_heatmap_btn'): self._heatmap_btn.setStyleSheet(us)
            if hasattr(self,'_export_btn'):  self._export_btn.setStyleSheet(us)

            try:
                sw = self.centralWidget().layout().itemAt(0).widget()
                for btn in sw.findChildren(QPushButton):
                    if "SWAP" in btn.text():
                        btn.setStyleSheet("QPushButton{background:transparent;color:#6366f1;border:1px dashed %s;border-radius:8px;padding:7px;font-size:11px;}QPushButton:hover{border-color:#6366f1;background:rgba(99,102,241,0.06);}" % ("#C7D2FE" if L else "#30363d"))
                        break
            except: pass

            for card in getattr(self,'cards',[]):
                card.light_mode = L
                card._update_style()

            self.map_w.update()
        except Exception as e:
            import traceback
            print("THEME ERROR:", e)
            traceback.print_exc()
    def _toggle_heatmap(self):
        self.map_w.show_heatmap = self._heatmap_btn.isChecked()
        self.map_w.update()

    def _get_weather_mult(self):
        idx = self._weather_combo.currentIndex()
        return [1.0, 1.05, 1.20, 1.40, 1.15][idx]

    def _export_route(self):
        if not self.routes: return
        import datetime as _dt
        route = self.routes[self.map_w.active_idx]
        fname = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             f"route_export_{_dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        lines = [
            "TBRGS — Route Export",
            f"Generated: {_dt.datetime.now().strftime('%d/%m/%Y %H:%M')}",
            f"Route #{route['rank']} — {route['total_time_str']}",
            f"Weather: {self._weather_combo.currentText()}",
            "="*50,
            "Turn-by-Turn Directions:",
            ""
        ]
        for i, (sid, loc) in enumerate(zip(route['path'], route.get('locations', route['path']))):
            prefix = "START" if i==0 else "END  " if i==len(route['path'])-1 else f"  {i:>2}."
            lines.append(f"{prefix}  Site {sid}: {loc}")
        lines += ["", "="*50, f"Total stops: {len(route['path'])}", f"Estimated time: {route['total_time_str']}"]
        with open(fname, 'w') as f:
            f.write("\n".join(lines))
        self._set_status(f"✓ Exported to {os.path.basename(fname)}", "#34d399")

    def _update_comparison_bar(self, routes):
        # Clear existing bar contents (keep label)
        while self._bar_layout.count() > 2:
            item = self._bar_layout.takeAt(2)
            if item.widget(): item.widget().deleteLater()

        if not routes:
            return

        fastest = routes[0]['total_time_seconds']
        slowest = max(r['total_time_seconds'] for r in routes)
        time_range = max(slowest - fastest, 1)

        for i, route in enumerate(routes):
            col = ROUTE_COLORS[i % len(ROUTE_COLORS)]
            bar_w = QWidget()
            bar_vl = QVBoxLayout(bar_w)
            bar_vl.setContentsMargins(0,0,0,0)
            bar_vl.setSpacing(2)

            lbl = QLabel(f"#{i+1}")
            lbl.setStyleSheet(f"color:{col.name()};font-size:9px;font-weight:700;background:transparent;")
            lbl.setAlignment(Qt.AlignCenter)

            # Bar fill proportional to time
            fill_ratio = (route['total_time_seconds'] - fastest) / time_range if time_range > 0 else 0
            bar_container = QWidget()
            bar_container.setFixedSize(60, 14)
            bar_container.setStyleSheet(f"background:#21262d;border-radius:3px;")
            fill = QWidget(bar_container)
            fill_w = max(6, int(60 * (1 - fill_ratio * 0.6)))
            fill.setGeometry(0, 0, fill_w, 14)
            fill.setStyleSheet(f"background:{col.name()};border-radius:3px;")

            time_lbl = QLabel(route['total_time_str'])
            time_lbl.setStyleSheet(f"color:{col.name()};font-size:8px;background:transparent;")
            time_lbl.setAlignment(Qt.AlignCenter)

            bar_vl.addWidget(lbl)
            bar_vl.addWidget(bar_container)
            bar_vl.addWidget(time_lbl)
            self._bar_layout.addWidget(bar_w)

        self._bar_layout.addStretch()


    def resizeEvent(self, event):
        """Ensure map redraws correctly on resize"""
        super().resizeEvent(event)
        self.map_w.update()

# ── Entry ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("TBRGS")
    app.setStyle("Fusion")
    win = TBRGSApp()
    win.show()
    sys.exit(app.exec_())
