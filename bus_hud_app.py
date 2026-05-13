#!/usr/bin/env python3
"""
Bus SafeGuard HUD - Python Desktop App
Hackathon Demo | Child Door-Safety Prevention System
Inspired by: Simon Gonzalez, Age 5 - Standish, Maine (Dec 2025)

Run:  python bus_hud_app.py
Deps: Only built-in tkinter (no pip install needed)
"""

import tkinter as tk
import threading, time, math, random
from datetime import datetime

try:
    import winsound
    AUDIO = True
except ImportError:
    AUDIO = False

# ── PALETTE ──────────────────────────────────────────
BG      = "#04080f"
PANEL   = "#07101e"
BORDER  = "#0d2545"
GREEN   = "#00ff88"
RED     = "#ff2244"
BLUE    = "#00cfff"
YELLOW  = "#ffcc00"
ORANGE  = "#ff8800"
DIM     = "#1a3050"
TEXT    = "#c8e8ff"
DIMTXT  = "#3a6080"


# ═══════════════════════════════════════════════════════
class BusHUD(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bus SafeGuard HUD v1.0  |  Built by Team DHURECE")
        self.configure(bg=BG)
        self.geometry("1280x760")
        self.minsize(1024, 640)

        # State
        self._running      = True
        self._cur_spd      = 0.0
        self._tgt_spd      = 28.0
        self._alert_active = False
        self._blink        = False
        self._emergency    = False
        self._fuel         = 74.0
        self._logs         = []

        # Build UI
        self._build_header()
        self._build_main()
        self._build_demo_panel()   # ← Manual judge buttons (bottom)

        # Threads
        threading.Thread(target=self._sim_loop,   daemon=True).start()
        threading.Thread(target=self._blink_loop, daemon=True).start()

        self._tick_clock()
        self._init_logs()
        self.protocol("WM_DELETE_WINDOW", lambda: (setattr(self,'_running',False), self.destroy()))

    # ═══════════════════ HEADER ══════════════════════
    def _build_header(self):
        h = tk.Frame(self, bg="#060d18", height=46)
        h.pack(fill="x")
        h.pack_propagate(False)
        row = tk.Frame(h, bg="#060d18")
        row.pack(fill="both", expand=True, padx=12, pady=6)

        tk.Label(row, text="SAFE",  bg="#060d18", fg=BLUE,  font=("Courier New",14,"bold")).pack(side="left")
        tk.Label(row, text="GUARD", bg="#060d18", fg=GREEN, font=("Courier New",14,"bold")).pack(side="left")
        tk.Label(row, text="  HUD v1.0", bg="#060d18", fg=DIMTXT, font=("Courier New",9)).pack(side="left")

        for lbl, val in [("ROUTE","COVAI"),("DRIVER","A.SYED"),("BUS ID","TN 47 S 2008"),("SCHOOL","Frozen Educational Institute-Kangeyam")]:
            f = tk.Frame(row, bg=BORDER, padx=8, pady=2)
            f.pack(side="left", padx=10)
            tk.Label(f, text=lbl, bg=BORDER, fg=DIMTXT, font=("Courier New",7)).pack()
            tk.Label(f, text=val, bg=BORDER, fg=BLUE,   font=("Courier New",9,"bold")).pack()

        self._clk = tk.Label(row, text="--:--:--", bg="#060d18", fg=GREEN, font=("Courier New",14,"bold"))
        self._clk.pack(side="right", padx=10)
        tk.Label(row, text="● ALL SYSTEMS ONLINE", bg="#060d18", fg=GREEN, font=("Courier New",8)).pack(side="right")

    # ═══════════════════ MAIN GRID ═══════════════════
    def _build_main(self):
        root = tk.Frame(self, bg=BG)
        root.pack(fill="both", expand=True, padx=6, pady=(0,4))
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        self._build_left(root)
        self._build_center(root)
        self._build_right(root)

    # ─────────── LEFT ───────────────────────────────
    def _build_left(self, parent):
        col = tk.Frame(parent, bg=BG, width=235)
        col.grid(row=0, column=0, sticky="nsew", padx=(0,4))
        col.pack_propagate(False)

        # Speed gauge
        sp = self._mkpanel(col, "⚡ VEHICLE SPEED")
        sp.pack(fill="x", pady=(0,4))
        self._gcv = tk.Canvas(sp, width=215, height=108, bg=PANEL, highlightthickness=0)
        self._gcv.pack(pady=4)
        self._draw_gauge(0)
        self._spd_lbl = tk.Label(sp, text="0", bg=PANEL, fg=GREEN, font=("Courier New",34,"bold"))
        self._spd_lbl.pack()
        tk.Label(sp, text="KM / H", bg=PANEL, fg=DIMTXT, font=("Courier New",8)).pack(pady=(0,8))

        # Door status
        dp = self._mkpanel(col, "🚪 DOOR STATUS")
        dp.pack(fill="x", pady=(0,4))
        g = tk.Frame(dp, bg=PANEL)
        g.pack(fill="x", padx=6, pady=(0,8))
        g.columnconfigure(0, weight=1); g.columnconfigure(1, weight=1)
        self._dcards = {}
        for nm, ico, r, c in [("FRONT DOOR","🚪",0,0),("REAR DOOR","🚪",0,1),
                                ("IR SENSOR","📡",1,0),("PROXIMITY","👁",1,1)]:
            card = tk.Frame(g, bg="#0a1428", pady=6,
                            highlightbackground=GREEN, highlightthickness=1)
            card.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")
            tk.Label(card, text=ico, bg="#0a1428", font=("Arial",14)).pack()
            tk.Label(card, text=nm,  bg="#0a1428", fg=DIMTXT, font=("Courier New",7)).pack()
            sv = "CLOSED" if "DOOR" in nm else ("CLEAR" if "IR" in nm else "SAFE")
            sl = tk.Label(card, text=sv, bg="#0a1428", fg=GREEN, font=("Courier New",8,"bold"))
            sl.pack()
            self._dcards[nm] = (card, sl)

        # Passengers
        pp = self._mkpanel(col, "👦 PASSENGERS")
        pp.pack(fill="x", pady=(0,4))
        row = tk.Frame(pp, bg=PANEL); row.pack(fill="x", padx=8)
        self._pax_lbl = tk.Label(row, text="23", bg=PANEL, fg=YELLOW, font=("Courier New",22,"bold"))
        self._pax_lbl.pack(side="left")
        tk.Label(row, text="20 / 30 seats", bg=PANEL, fg=DIMTXT, font=("Courier New",8)).pack(side="left", pady=6)
        bar_bg = tk.Frame(pp, bg=DIM, height=6); bar_bg.pack(fill="x", padx=8, pady=(2,8))
        bar_bg.pack_propagate(False)
        self._pax_bar = tk.Frame(bar_bg, bg=BLUE, height=6)
        self._pax_bar.place(relx=0, rely=0, relwidth=0.48, relheight=1)

        # Route
        rp = self._mkpanel(col, "🗺 ROUTE INFO")
        rp.pack(fill="both", expand=True)
        self._rte = {}
        for k, v in [("NEXT STOP","PALLADAM"),("ETA","30 MIN"),
                      ("STOPS LEFT","6"),("DISTANCE","4.2 KM"),
                      ("FUEL","74%"),("ENGINE","NORMAL")]:
            r = tk.Frame(rp, bg=PANEL); r.pack(fill="x", padx=8, pady=2)
            tk.Label(r, text=k, bg=PANEL, fg=DIMTXT, font=("Courier New",7)).pack(side="left")
            lb = tk.Label(r, text=v, bg=PANEL, fg=TEXT, font=("Courier New",8,"bold"))
            lb.pack(side="right")
            self._rte[k] = lb

    # ─────────── CENTER ─────────────────────────────
    def _build_center(self, parent):
        col = tk.Frame(parent, bg=BG)
        col.grid(row=0, column=1, sticky="nsew")
        col.rowconfigure(1, weight=1)
        col.columnconfigure(0, weight=1)

        # Alert strip
        self._afr = tk.Frame(col, bg="#180a0a", highlightbackground=RED, highlightthickness=1)
        self._afr.grid(row=0, column=0, sticky="ew", pady=(0,4))
        inner = tk.Frame(self._afr, bg="#180a0a")
        inner.pack(fill="x", padx=10, pady=8)
        tk.Label(inner, text="⚠", bg="#180a0a", fg=YELLOW, font=("Arial",16)).pack(side="left", padx=(0,8))
        txt = tk.Frame(inner, bg="#180a0a"); txt.pack(side="left", fill="x", expand=True)
        self._atitle = tk.Label(txt, text="SYSTEM STANDBY — ALL CLEAR",
                                bg="#180a0a", fg=RED, font=("Courier New",10,"bold"))
        self._atitle.pack(anchor="w")
        self._adesc = tk.Label(txt, text="All sensors nominal. Child detection armed.",
                               bg="#180a0a", fg="#b07070", font=("Courier New",8),
                               wraplength=420, justify="left")
        self._adesc.pack(anchor="w")
        bc = tk.Frame(inner, bg="#180a0a"); bc.pack(side="right")
        self._atime = tk.Label(bc, text="", bg="#180a0a", fg=RED, font=("Courier New",7))
        self._atime.pack()
        tk.Button(bc, text="ACK", bg="#180a0a", fg=RED, font=("Courier New",8),
                  relief="flat", highlightbackground=RED, highlightthickness=1,
                  cursor="hand2", command=self._ack).pack(pady=3)

        # Camera row
        cr = tk.Frame(col, bg=BG)
        cr.grid(row=1, column=0, sticky="nsew")
        for i in range(3): cr.columnconfigure(i, weight=1)
        cr.rowconfigure(0, weight=1)
        self._cv_front = self._mkcam(cr, "CAM-1 · FRONT ROAD", 0)
        self._cv_door  = self._mkcam(cr, "CAM-2 · DOOR SENSOR", 1)
        self._cv_rear  = self._mkcam(cr, "CAM-3 · REAR MIRROR", 2)
        self._anim_front(); self._anim_door(); self._anim_rear()

        # E-Stop
        self._estop = tk.Button(col,
            text="🛑  EMERGENCY STOP  —  PRESS TO HALT BUS  🛑",
            bg="#1a0508", fg=RED, font=("Courier New",11,"bold"),
            relief="flat", cursor="hand2", pady=10,
            highlightbackground=RED, highlightthickness=2,
            command=self._e_stop)
        self._estop.grid(row=2, column=0, sticky="ew", pady=(4,0))
        self._estop.bind("<Enter>", lambda e: self._estop.config(bg="#330a10"))
        self._estop.bind("<Leave>", lambda e: self._estop.config(bg="#1a0508"))

    def _mkcam(self, parent, label, col_idx):
        f = tk.Frame(parent, bg="#000d1a", highlightbackground=BORDER, highlightthickness=1)
        f.grid(row=0, column=col_idx, sticky="nsew", padx=3)
        hdr = tk.Frame(f, bg="#000d1a"); hdr.pack(fill="x", padx=6, pady=4)
        tk.Label(hdr, text=label, bg="#000d1a", fg=BLUE, font=("Courier New",8,"bold")).pack(side="left")
        tk.Label(hdr, text="● REC", bg="#000d1a", fg=RED, font=("Courier New",7)).pack(side="right")
        cv = tk.Canvas(f, bg="#000d1a", highlightthickness=0, height=150)
        cv.pack(fill="both", expand=True, padx=4, pady=2)
        foot = tk.Frame(f, bg="#000000"); foot.pack(fill="x", padx=4, pady=(0,4))
        tk.Label(foot, text="1080p 30fps", bg="#000000", fg=DIMTXT, font=("Courier New",7)).pack(side="left")
        if "DOOR" in label:
            self._door_st_lbl = tk.Label(foot, text="AI ON", bg="#000000", fg=GREEN, font=("Courier New",7))
            self._door_st_lbl.pack(side="right")
        else:
            tk.Label(foot, text="AI ON", bg="#000000", fg=GREEN, font=("Courier New",7)).pack(side="right")
        return cv

    # ─────────── RIGHT ──────────────────────────────
    def _build_right(self, parent):
        col = tk.Frame(parent, bg=BG, width=215)
        col.grid(row=0, column=2, sticky="nsew", padx=(4,0))
        col.pack_propagate(False)

        # Sensors
        sp = self._mkpanel(col, "📡 LIVE SENSORS")
        sp.pack(fill="x", pady=(0,4))
        g = tk.Frame(sp, bg=PANEL); g.pack(fill="x", padx=6, pady=(0,8))
        g.columnconfigure(0,weight=1); g.columnconfigure(1,weight=1)
        self._slbls = {}
        for em, nm, vl, cl, r, c in [
            ("🌡️","ENGINE\nTEMP","82°C",BLUE,0,0),
            ("🔋","BATTERY","98%",GREEN,0,1),
            ("💨","AIR BRAKES","NOMINAL",GREEN,1,0),
            ("📶","SIGNAL","STRONG",GREEN,1,1),
            ("⚙️","RPM","1,240",BLUE,2,1),
        ]:
            card = tk.Frame(g, bg="#0a1428", pady=6)
            card.grid(row=r, column=c, padx=2, pady=2, sticky="nsew")
            tk.Label(card, text=em, bg="#0a1428", font=("Arial",12)).pack()
            tk.Label(card, text=nm, bg="#0a1428", fg=DIMTXT, font=("Courier New",6), justify="center").pack()
            lb = tk.Label(card, text=vl, bg="#0a1428", fg=cl, font=("Courier New",8,"bold"))
            lb.pack()
            self._slbls[nm.replace("\n","")] = lb

        # Map
        mp = self._mkpanel(col, "📍 ROUTE MAP — COVAI, TN")
        mp.pack(fill="x", pady=(0,4))
        self._mapcv = tk.Canvas(mp, bg="#040c14", height=105, highlightthickness=0)
        self._mapcv.pack(fill="x", padx=6, pady=(0,6))
        self._anim_map()

        # Log
        lp = self._mkpanel(col, "📋 EVENT LOG")
        lp.pack(fill="both", expand=True, pady=(0,4))
        self._logcv = tk.Canvas(lp, bg=PANEL, highlightthickness=0)
        self._logcv.pack(fill="both", expand=True, padx=4, pady=(0,6))

        # Checklist
        cp = self._mkpanel(col, "✅ SAFETY CHECKLIST")
        cp.pack(fill="x")
        for ico, txt, c in [("✅","All cameras active",TEXT),
                              ("✅","Door sensors calibrated",TEXT),
                              ("✅","Person detection ",TEXT),
                              ("✅","Emergency stop tested",TEXT),
                              ("⚠️","Person near rear cam",YELLOW)]:
            r = tk.Frame(cp, bg=PANEL); r.pack(fill="x", padx=8, pady=1)
            tk.Label(r, text=ico, bg=PANEL, font=("Arial",10)).pack(side="left")
            tk.Label(r, text=txt, bg=PANEL, fg=c, font=("Courier New",8)).pack(side="left", padx=4)
        tk.Label(cp, text="", bg=PANEL).pack(pady=2)

    # ═══════════════════ DEMO PANEL ══════════════════
    def _build_demo_panel(self):
        """Bottom bar """
        outer = tk.Frame(self, bg="#020509",
                         highlightbackground="#1a4070", highlightthickness=1)
        outer.pack(fill="x", side="bottom", padx=6, pady=(0,6))

        # Title label
        tk.Label(outer, text="  🎮  DEMO CONTROL",
                 bg="#020509", fg=YELLOW,
                 font=("Courier New",9,"bold")).pack(side="left", padx=4)
        tk.Frame(outer, bg="#1a4070", width=1).pack(side="left", fill="y", pady=4, padx=4)

        scenarios = [
            ("✅  RESET\nAll Clear",           GREEN,  "#061a06", self._demo_reset),
            ("🚨  SCENARIO 1\nPerson in Door Zone",  RED,    "#1a0508", self._demo_s1),
            ("⚡  SCENARIO 2\nBus Moves + Door Open", ORANGE, "#1a0d00", self._demo_s2),
            ("👁  SCENARIO 3\nRear Blind Spot",     YELLOW, "#1a1400", self._demo_s3),
            ("🛑  SCENARIO 4\nEmergency Stop",      "#ff6600","#1a0800",self._demo_s4),
        ]

        for txt, fg, bgc, cmd in scenarios:
            btn = tk.Button(outer, text=txt, bg=bgc, fg=fg,
                            font=("Courier New",8,"bold"), relief="flat",
                            cursor="hand2", padx=12, pady=6, justify="center",
                            highlightbackground=fg, highlightthickness=1,
                            command=cmd)
            btn.pack(side="left", padx=4, pady=6)
            btn.bind("<Enter>", lambda e, b=btn, f=fg:    b.config(bg=f, fg="black"))
            btn.bind("<Leave>", lambda e, b=btn, bg_=bgc, fg_=fg: b.config(bg=bg_, fg=fg_))

        tk.Frame(outer, bg="#1a4070", width=1).pack(side="left", fill="y", pady=4, padx=4)
        self._demo_lbl = tk.Label(outer,
                                   text="● STANDBY — Press a scenario",
                                   bg="#020509", fg=DIMTXT,
                                   font=("Courier New",8))
        self._demo_lbl.pack(side="left", padx=8)

    # ═══════════════════ DEMO HANDLERS ═══════════════
    def _demo_reset(self):
        """Reset everything to All Clear."""
        self._emergency = False
        self._alert_active = False
        self._tgt_spd = 28.0
        for nm, st in [("FRONT DOOR","CLOSED"),("REAR DOOR","CLOSED"),
                        ("IR SENSOR","CLEAR"),("PROXIMITY","SAFE")]:
            card, lbl = self._dcards[nm]
            card.config(highlightbackground=GREEN)
            lbl.config(text=st, fg=GREEN)
        self._atitle.config(text="SYSTEM STANDBY — ALL CLEAR", fg=RED)
        self._adesc.config(text="All sensors nominal.")
        self._afr.config(bg="#180a0a")
        self._estop.config(bg="#1a0508", fg=RED,
                           text="🛑  EMERGENCY STOP  —  PRESS TO HALT BUS  🛑")
        self._demo_lbl.config(text="✅ RESET — All systems clear.", fg=GREEN)
        self._log("ok", "System reset. All clear.")

    def _demo_s1(self):
        """SCENARIO 1: Person cloth in closing door ."""
        if self._emergency: return
        self._alert_active = True
        self._tgt_spd = 0.0
        for nm, st, col in [("FRONT DOOR","OPEN",RED),
                              ("IR SENSOR","BLOCKED!",RED),
                              ("PROXIMITY","PERSON!",RED)]:
            card, lbl = self._dcards[nm]
            card.config(highlightbackground=col)
            lbl.config(text=st, fg=col)
        self._atitle.config(text="🚨 CRITICAL: PERSON IN DOOR ZONE — STOP IMMEDIATELY!")
        self._adesc.config(text="IR depth + proximity triggered.BUS MUST NOT MOVE.")
        self._atime.config(text=datetime.now().strftime("%H:%M:%S"))
        self._demo_lbl.config(text="🚨 S1: Child in door zone — bus halted!", fg=RED)
        self._log("warn", "DEMO S1: Child in door zone!")
        self._beep([(1000,200),(800,200),(1000,200)])

    def _demo_s2(self):
        """SCENARIO 2: Bus begins moving while door is still open — interlock activates."""
        if self._emergency: return
        self._alert_active = True
        self._tgt_spd = 45.0   # tries to accelerate
        card, lbl = self._dcards["FRONT DOOR"]
        card.config(highlightbackground=ORANGE)
        lbl.config(text="OPEN WHILE MOVING!", fg=ORANGE)
        self._atitle.config(text="⚡ DANGER: BUS ACCELERATING WITH DOOR OPEN — INTERLOCK ENGAGED!")
        self._adesc.config(text="Motion-door interlock triggered. Speed override blocked. Without this system, driver is unaware.")
        self._atime.config(text=datetime.now().strftime("%H:%M:%S"))
        self._demo_lbl.config(text="⚡ S2: Bus moving + door open — speed override blocked!", fg=ORANGE)
        self._log("warn", "DEMO S2: Motion interlock triggered!")
        # Interlock — force stop after 0.5s
        self.after(500, lambda: setattr(self, '_tgt_spd', 0.0))
        self._beep([(500,100)]*4)
        self.after(9000, self._demo_reset)

    def _demo_s3(self):
        """SCENARIO 3: Person in rear blind spot — shows what driver CANNOT see without system."""
        if self._emergency: return
        self._atitle.config(text="⚠ WARNING: PERSON IN REAR BLIND SPOT — AI CAM-3 DETECTION ONLY")
        self._adesc.config(text="Driver has ZERO visibility here. Without AI cam, bus would reverse into that person. System alerts automatically.")
        self._atime.config(text=datetime.now().strftime("%H:%M:%S"))
        self._demo_lbl.config(text="👁 S3: Rear blind spot — driver cannot see, AI can!", fg=YELLOW)
        self._log("warn", "DEMO S3: Rear blind spot person detected by AI.")
        self._beep([(700,300)])
        self.after(8000, self._demo_reset)

    def _demo_s4(self):
        """SCENARIO 4: Driver manually triggers emergency stop."""
        self._e_stop()
        self._demo_lbl.config(text="🛑 S4: Emergency stop — dispatch + school notified!", fg="#ff6600")
        self._log("warn", "DEMO S4: Emergency stop activated.")

    def _beep(self, pattern):
        if not AUDIO: return
        def _play():
            for freq, dur in pattern:
                try: winsound.Beep(freq, dur)
                except: pass
                time.sleep(0.05)
        threading.Thread(target=_play, daemon=True).start()

    # ═══════════════════ HELPERS ═════════════════════
    def _mkpanel(self, parent, title):
        f = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        tk.Label(f, text=f"  {title}", bg=PANEL, fg=BLUE, font=("Courier New",7)).pack(anchor="w", pady=(6,2))
        return f

    def _draw_gauge(self, spd):
        c = self._gcv; c.delete("all")
        cx, cy, R = 107, 105, 83
        SPAN, START = 240, 210
        c.create_arc(cx-R, cy-R, cx+R, cy+R, start=START-SPAN,
                     extent=SPAN, style="arc", outline=DIM, width=8)
        pct = min(spd / 80.0, 1.0)
        if pct > 0:
            col = GREEN if pct < 0.6 else (YELLOW if pct < 0.8 else RED)
            c.create_arc(cx-R, cy-R, cx+R, cy+R,
                         start=START - SPAN*pct, extent=SPAN*pct - SPAN,
                         style="arc", outline=col, width=8)
        for i in range(9):
            a = math.radians(START - SPAN * i / 8)
            x1 = cx+(R-10)*math.cos(a); y1 = cy-(R-10)*math.sin(a)
            x2 = cx+R*math.cos(a);      y2 = cy-R*math.sin(a)
            c.create_line(x1,y1,x2,y2, fill=DIM)
        for sv, ang in [(0,START),(40,90),(80,START-SPAN)]:
            a = math.radians(ang)
            x = cx+(R-22)*math.cos(a); y = cy-(R-22)*math.sin(a)
            c.create_text(x, y, text=str(sv), fill=DIMTXT, font=("Courier New",7))

    # ═══════════════════ ANIMATIONS ══════════════════
    def _anim_front(self):
        if not self._running: return
        c = self._cv_front; c.delete("all")
        W = c.winfo_width() or 200; H = c.winfo_height() or 150
        c.create_rectangle(0,0,W,H*0.55, fill="#071510", outline="")
        c.create_rectangle(0,H*0.55,W,H, fill="#141414", outline="")
        off = int(time.time()*60) % 40
        for x in range(-off, W+40, 40):
            c.create_rectangle(x, H*0.72, x+20, H*0.76, fill=YELLOW, outline="")
        for tx in [W*0.15, W*0.45, W*0.75]:
            c.create_rectangle(tx-2,H*0.35,tx+2,H*0.55, fill="#1a3a1a", outline="")
            c.create_oval(tx-12,H*0.2,tx+12,H*0.38, fill="#1a3a1a", outline="")
        self.after(80, self._anim_front)

    def _anim_door(self):
        if not self._running: return
        c = self._cv_door; c.delete("all")
        W = c.winfo_width() or 200; H = c.winfo_height() or 150
        c.create_rectangle(0,0,W,H, fill="#040c14", outline="")
        if self._alert_active:
            bg = "#2a0008" if self._blink else "#040c14"
            c.create_rectangle(0,0,W,H, fill=bg, outline="")
            c.create_text(W//2, H*0.28, text="⚠ OBSTRUCTION", fill=RED, font=("Courier New",9,"bold"))
            c.create_text(W//2, H*0.50, text="PERSON DETECTED", fill=RED, font=("Courier New",11,"bold"))
            c.create_text(W//2, H*0.70, text="DOOR BLOCKED",   fill=YELLOW, font=("Courier New",8))
            try: self._door_st_lbl.config(text="⚠ BLOCKED", fg=RED)
            except: pass
        else:
            mid = W//2; dw = int(W*0.37); gap = int(W*0.06)
            c.create_rectangle(mid-dw-gap,H*0.12,mid-gap,H*0.88, fill="#0a1f30", outline="#1a4060")
            c.create_rectangle(mid+gap,H*0.12,mid+dw+gap,H*0.88, fill="#0a1f30", outline="#1a4060")
            c.create_line(mid,H*0.15,mid,H*0.85, fill=GREEN, width=2)
            c.create_text(W//2,H*0.93, text="SENSOR CLEAR", fill=GREEN, font=("Courier New",7))
            try: self._door_st_lbl.config(text=" SAFEDRIVE AI ON", fg=GREEN)
            except: pass
        self.after(120, self._anim_door)

    def _anim_rear(self):
        if not self._running: return
        c = self._cv_rear; c.delete("all")
        W = c.winfo_width() or 200; H = c.winfo_height() or 150
        c.create_rectangle(0,0,W,H, fill="#040c14", outline="")
        c.create_oval(W*0.08,H*0.06,W*0.92,H*0.94, fill="#040e1a", outline=BORDER, width=2)
        c.create_rectangle(W*0.25,H*0.58,W*0.75,H*0.94, fill="#111111", outline="")
        b = int(math.sin(time.time()*2)*4)
        c.create_text(W//2, H*0.42+b, text="👶", font=("Arial",18))
        c.create_text(W//2, H*0.82, text="⚠ PERSON NEARBY", fill=YELLOW, font=("Courier New",7,"bold"))
        self.after(100, self._anim_rear)

    def _anim_map(self):
        if not self._running: return
        c = self._mapcv; c.delete("all")
        W = c.winfo_width() or 200; H = 105
        for x in range(0,W,20): c.create_line(x,0,x,H, fill="#0a1428")
        for y in range(0,H,20): c.create_line(0,y,W,y, fill="#0a1428")
        c.create_line(W*0.08,H*0.3,W*0.88,H*0.3, fill=BLUE, width=2)
        for sx in [W*0.35, W*0.6]:
            c.create_oval(sx-4,H*0.27,sx+4,H*0.33, fill=YELLOW, outline="")
        c.create_text(W*0.35,H*0.47, text="PALLADAM", fill=YELLOW, font=("Courier New",6))
        c.create_text(W*0.6,H*0.47,  text="SINGANALLUR BUS STATION", fill=YELLOW, font=("Courier New",6))
        t = (time.time()*0.05) % 0.78
        bx = W*(0.08 + t)
        c.create_oval(bx-5,H*0.25,bx+5,H*0.35, fill=GREEN, outline="")
        c.create_text(W*0.88,H*0.88, text="COVAI,TN", fill=DIMTXT, font=("Courier New",6))
        self.after(180, self._anim_map)

    # ═══════════════════ SIMULATION ══════════════════
    def _sim_loop(self):
        while self._running:
            self._cur_spd += (self._tgt_spd - self._cur_spd) * 0.05
            spd = max(0.0, self._cur_spd)
            rpm  = int(800 + spd*28 + random.randint(-60,60))
            temp = int(78  + spd*0.12 + random.randint(-2,2))
            self.after(0, self._ui_upd, spd, rpm, temp)
            time.sleep(0.05)

    def _ui_upd(self, spd, rpm, temp):
        try:
            self._spd_lbl.config(text=str(int(spd)))
            self._draw_gauge(spd)
            if "RPM"        in self._slbls: self._slbls["RPM"].config(text=f"{rpm:,}")
            if "ENGINETEMP" in self._slbls: self._slbls["ENGINETEMP"].config(text=f"{temp}°C")
            self._fuel -= 0.0003
            self._rte["FUEL"].config(text=f"{int(self._fuel)}%")
        except tk.TclError: pass

    def _blink_loop(self):
        while self._running:
            self._blink = not self._blink
            if self._alert_active:
                col = "#2a0008" if self._blink else "#180a0a"
                self.after(0, lambda c=col: self._afr.config(bg=c))
            time.sleep(0.45)

    # ═══════════════════ ALERT / EVENTS ══════════════
    def _ack(self):
        self._log("info", "Driver acknowledged alert.")
        self._demo_reset()

    def _e_stop(self):
        self._emergency = True
        self._tgt_spd = 0.0
        self._estop.config(bg=RED, fg="black",
                           text="🛑  BUS HALTED — EMERGENCY STOP ACTIVE  🛑")
        self._atitle.config(text="🛑 EMERGENCY STOP — VEHICLE HALTING")
        self._adesc.config(text="Dispatch notified. School alerted. All passengers must stay seated.")
        self._beep([(440,400),(220,600)])

    def _log(self, t, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self._logs.insert(0, (t, ts, msg))
        if len(self._logs) > 10: self._logs.pop()
        self._draw_log()

    def _draw_log(self):
        try:
            c = self._logcv; c.delete("all")
            cm = {"ok":GREEN, "warn":RED, "info":BLUE}
            y = 4
            for t, ts, msg in self._logs[:6]:
                c.create_text(4, y, text=f"[{ts}]", anchor="nw", fill=DIMTXT, font=("Courier New",7))
                y += 12
                c.create_text(8, y, text=msg[:30], anchor="nw", fill=cm.get(t,TEXT), font=("Courier New",7))
                y += 13
                c.create_line(0, y, 220, y, fill=BORDER)
                y += 3
        except tk.TclError: pass

    def _init_logs(self):
        for t, m in [("info","Route COVAI started. 20 onboard."),
                      ("ok", "Front door closed — CLEAR."),
                      ("ok", "Child detection AI armed."),
                      ("info","Stop 1/7 — Palladam ETA 30min.")]:
            self._log(t, m)

    def _tick_clock(self):
        try:
            self._clk.config(text=datetime.now().strftime("%H:%M:%S"))
            self.after(1000, self._tick_clock)
        except tk.TclError: pass


# ═══════════════════════════════════════════════════════
if __name__ == "__main__":
    app = BusHUD()
    app.mainloop()
