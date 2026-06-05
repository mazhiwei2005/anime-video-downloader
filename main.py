#!/usr/bin/env python3
"""稀饭视频工具箱 Pro - 主框架引擎"""
import os, sys, math, random, time
import tkinter as tk
from tkinter import font as tkfont

# ═══════════════════════════════════════════
#  配色系统
# ═══════════════════════════════════════════
C = {
    "primary":       "#2F7BFF",
    "primary_dark":  "#1A5FCC",
    "primary_light": "#E8F0FF",
    "primary_glow":  "#5A9BFF",
    "gradient_s":    "#2F7BFF",
    "gradient_e":    "#6C5CE7",
    "bg":            "#F0F2F5",
    "sidebar":       "#FAFBFC",
    "sidebar_sel":   "#E8F0FF",
    "card":          "#FFFFFF",
    "card_hover":    "#F6F9FF",
    "text":          "#1A1A2E",
    "text2":         "#6B7280",
    "text3":         "#9CA3AF",
    "border":        "#E5E7EB",
    "success":       "#10B981",
    "warning":       "#F59E0B",
    "danger":        "#EF4444",
    "topbar":        "#FFFFFF",
    "bottombar":     "#FAFBFC",
}

# ═══════════════════════════════════════════
#  粒子系统
# ═══════════════════════════════════════════
class ParticleSystem:
    def __init__(self, canvas, w, h):
        self.cv, self.w, self.h = canvas, w, h
        self.ps = [{"x": random.uniform(0,w), "y": random.uniform(0,h),
                     "r": random.uniform(1.5,3), "dx": random.uniform(-0.25,0.25),
                     "dy": random.uniform(-0.15,0.15), "a": random.uniform(0.12,0.35),
                     "ph": random.uniform(0,6.28)} for _ in range(30)]
        self.ls = [{"x": random.uniform(80,w-80), "y": random.uniform(80,h-80),
                     "r": random.uniform(100,180), "dx": random.uniform(-0.3,0.3),
                     "dy": random.uniform(-0.2,0.2), "a": random.uniform(0.02,0.05)} for _ in range(3)]

    def update(self):
        self.cv.delete("p")
        t = time.time()
        for l in self.ls:
            l["x"] += l["dx"]; l["y"] += l["dy"]
            if l["x"]<-l["r"] or l["x"]>self.w+l["r"]: l["dx"]*=-1
            if l["y"]<-l["r"] or l["y"]>self.h+l["r"]: l["dy"]*=-1
            a = max(0,min(255,int(l["a"]*255*(1+0.3*math.sin(t*0.4)))))
            try: self.cv.create_oval(l["x"]-l["r"],l["y"]-l["r"],l["x"]+l["r"],l["y"]+l["r"],
                                      outline=f"#{a:02x}{min(255,a+20):02x}ff", fill="", tags="p")
            except: pass
        for p in self.ps:
            p["x"]+=p["dx"]; p["y"]+=p["dy"]+math.sin(t*0.7+p["ph"])*0.12
            if p["x"]<-10: p["x"]=self.w+10
            if p["x"]>self.w+10: p["x"]=-10
            if p["y"]<-10: p["y"]=self.h+10
            if p["y"]>self.h+10: p["y"]=-10
            a=max(0,min(255,int(p["a"]*255*(0.7+0.3*math.sin(t+p["ph"])))))
            try: self.cv.create_oval(p["x"]-p["r"],p["y"]-p["r"],p["x"]+p["r"],p["y"]+p["r"],
                                      fill=f"#{0x2F:02x}{0x7B:02x}{min(255,0xFF+a//3):02x}", outline="", tags="p")
            except: pass

# ═══════════════════════════════════════════
#  发光按钮
# ═══════════════════════════════════════════
class GlowButton(tk.Canvas):
    def __init__(self, parent, text="", command=None, style="primary", width=130, height=42, **kw):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent["bg"], **kw)
        self.cmd, self.text, self.w_, self.h_ = command, text, width, height
        self._hov=False; self._prs=False; self._gp=0; self._rp=[]
        s = {"primary":(C["primary"],C["primary_dark"],"#FFF",C["primary_glow"]),
             "success":(C["success"],"#059669","#FFF","#34D399"),
             "danger":(C["danger"],"#DC2626","#FFF","#F87171"),
             "secondary":("#E5E7EB","#D1D5DB",C["text"],"#F3F4F6"),
             "ghost":("","",C["primary"],C["primary_light"])}
        self.bg_n,self.bg_h,self.fg,self.glow = s.get(style,s["primary"])
        self._draw()
        self.bind("<Enter>",lambda e:self._set(True)); self.bind("<Leave>",lambda e:self._set(False))
        self.bind("<ButtonPress-1>",self._press); self.bind("<ButtonRelease-1>",self._release)

    def _draw(self):
        self.delete("all"); w,h=self.w_,self.h_
        if self._hov and self.glow:
            for i in range(3):
                try: self.create_oval(-i*4,-i*3,w+i*4,h+i*3,outline=self.glow,width=1,fill="")
                except: pass
        bg = self.bg_n
        if self._hov and bg:
            try:
                hv = bg.lstrip("#"); r,g,b = int(hv[0:2],16),int(hv[2:4],16),int(hv[4:6],16)
                bg = f"#{min(255,r+12):02x}{min(255,g+12):02x}{min(255,b+12):02x}"
            except: pass
        if self._prs and bg:
            try:
                hv = bg.lstrip("#"); r,g,b = int(hv[0:2],16),int(hv[2:4],16),int(hv[4:6],16)
                bg = f"#{max(0,r-15):02x}{max(0,g-15):02x}{max(0,b-15):02x}"
            except: pass
        if bg:
            self._rr(0,0,w,h,12,fill=bg,outline="")
        for rx,ry,rr,ra in self._rp:
            if ra>0: self.create_oval(rx-rr,ry-rr,rx+rr,ry+rr,outline=self.glow,width=1,fill="")
        off = 1 if self._prs else 0
        self.create_text(w//2,h//2+off,text=self.text,fill=self.fg,font=("微软雅黑",10,"bold"))

    def _rr(self,x1,y1,x2,y2,r,**kw):
        pts=[x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1]
        return self.create_polygon(pts,smooth=True,**kw)

    def _set(self,v):
        self._hov=v; self._draw()
        if v: self.configure(cursor="hand2"); self._glow()
    def _glow(self):
        if not self._hov: return
        self._gp+=0.15; self._draw(); self.after(50,self._glow)
    def _press(self,e):
        self._prs=True; self._rp.append([e.x,e.y,0,255]); self._rip(); self._draw()
    def _release(self,e):
        self._prs=False; self._draw()
        if self.cmd: self.cmd()
    def _rip(self):
        nr=[]
        for rx,ry,rr,ra in self._rp:
            rr+=3; ra-=8
            if ra>0 and rr<max(self.w_,self.h_): nr.append([rx,ry,rr,ra])
        self._rp=nr; self._draw()
        if self._rp: self.after(30,self._rip)

# ═══════════════════════════════════════════
#  流光进度条
# ═══════════════════════════════════════════
class GlowProgress(tk.Canvas):
    def __init__(self, parent, width=300, height=20, **kw):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent["bg"], **kw)
        self.w_,self.h_=width,height; self._v=0; self._ph=0; self._on=False; self._draw()
    def set(self,v):
        self._v=max(0,min(100,v))
        if self._v>0 and not self._on: self._on=True; self._anim()
        self._draw()
    def _draw(self):
        self.delete("all"); w,h=self.w_,self.h_; r=h//2
        self._rr(0,0,w,h,r,fill="#E5E7EB",outline="")
        if self._v>0:
            fw=max(h,int(w*self._v/100))
            self._rr(0,0,fw,h,r,fill=C["primary"],outline="")
            if self._on:
                gx=int(self._ph*w)%fw
                for i in range(15):
                    px=gx-i*3
                    if 0<px<fw:
                        a=max(0,200-i*13)
                        try: self.create_line(px,3,px,h-3,fill=f"#{0xFF:02x}{0xFF:02x}{0xFF:02x}",width=1)
                        except: pass
            self.create_text(w//2,h//2,text=f"{self._v:.0f}%",fill="#FFF",font=("Consolas",9,"bold"))
    def _rr(self,x1,y1,x2,y2,r,**kw):
        pts=[x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1]
        return self.create_polygon(pts,smooth=True,**kw)
    def _anim(self):
        if self._v<=0: self._on=False; return
        self._ph+=0.02; self._draw(); self.after(50,self._anim)

# ═══════════════════════════════════════════
#  数据卡片
# ═══════════════════════════════════════════
class StatCard(tk.Frame):
    def __init__(self, parent, colors, icon, title, value, accent=None):
        super().__init__(parent, bg=colors["card"], padx=18, pady=14)
        self.C = colors
        self._accent = accent or colors["primary"]
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        top = tk.Frame(self, bg=colors["card"])
        top.pack(fill=tk.X)
        tk.Label(top, text=icon, font=("微软雅黑", 18), bg=colors["card"]).pack(side=tk.LEFT)
        tk.Label(top, text=title, font=("微软雅黑", 10), bg=colors["card"],
                 fg=colors["text2"]).pack(side=tk.LEFT, padx=8)
        self._val = tk.Label(self, text=value, font=("Consolas", 26, "bold"),
                             bg=colors["card"], fg=self._accent)
        self._val.pack(anchor="w", pady=(6, 0))
        # 底部光条
        self._bar = tk.Frame(self, bg=self._accent, height=3)
        self._bar.pack(fill=tk.X, pady=(8, 0))

    def set_value(self, v):
        self._val.config(text=v)

    def _on_enter(self, e):
        self.configure(bg=self.C["card_hover"])
        for ch in self.winfo_children():
            try: ch.configure(bg=self.C["card_hover"])
            except: pass
            for gc in ch.winfo_children():
                try: gc.configure(bg=self.C["card_hover"])
                except: pass

    def _on_leave(self, e):
        self.configure(bg=self.C["card"])
        for ch in self.winfo_children():
            try: ch.configure(bg=self.C["card"])
            except: pass
            for gc in ch.winfo_children():
                try: gc.configure(bg=self.C["card"])
                except: pass

# ═══════════════════════════════════════════
#  主应用
# ═══════════════════════════════════════════
class App:
    NAV = [
        ("🏠", "首页",         "dashboard",    None),
        None,  # 分隔符
        ("📥", "下载中心",     None,           None),
        ("  ", "  视频下载",   "download",     "download"),
        ("  ", "  批量下载",   "batch_dl",     "download"),
        ("  ", "  下载队列",   "queue",        "download"),
        ("  ", "  历史记录",   "history",      "download"),
        None,
        ("🎬", "视频工具",     None,           None),
        ("  ", "  视频处理",   "video_proc",   "video"),
        ("  ", "  视频分割",   "video_split",  "video"),
        ("  ", "  视频合并",   "video_merge",  "video"),
        ("  ", "  视频压缩",   "compress",     "video"),
        ("  ", "  格式转换",   "convert",      "video"),
        ("  ", "  视频套框",   "video_frame",  "video"),
        None,
        ("🖼️", "播放器",      None,           None),
        ("  ", "  画中画",     "pip",          "player"),
        ("  ", "  本地播放",   "local_play",   "player"),
        None,
        ("🤖", "AI工具",      None,           None),
        ("  ", "  AI字幕",     "ai_sub",       "ai"),
        ("  ", "  AI去水印",   "ai_wm",        "ai"),
        ("  ", "  AI封面",     "ai_cover",     "ai"),
        None,
        ("⚙️", "系统",        None,           None),
        ("  ", "  设置",       "settings",     "sys"),
        ("  ", "  关于软件",   "about",        "sys"),
    ]

    def __init__(self, root):
        self.root = root
        self.root.title("稀饭视频工具箱 Pro")
        self.root.geometry("1360x820")
        self.root.minsize(1100, 700)
        self.root.configure(bg=C["bg"])
        self.root._app_ref = self
        self.current_page = None
        self.pages = {}
        self.nav_btns = {}
        self._build()
        self._init_pages()
        self._startup_anim()

    def _build(self):
        # 粒子背景
        self.bg_cv = tk.Canvas(self.root, bg=C["bg"], highlightthickness=0)
        self.bg_cv.place(x=0,y=0,relwidth=1,relheight=1)
        self.root.update_idletasks()
        self.particles = ParticleSystem(self.bg_cv, self.root.winfo_width(), self.root.winfo_height())
        self._p_loop()

        # 主容器
        self.main = tk.Frame(self.root, bg=C["bg"])
        self.main.place(x=0,y=0,relwidth=1,relheight=1)

        # ── 顶部状态栏 ──
        self.topbar = tk.Frame(self.main, bg=C["topbar"], height=52)
        self.topbar.pack(fill=tk.X)
        self.topbar.pack_propagate(False)

        # 左: Logo
        lf = tk.Frame(self.topbar, bg=C["topbar"])
        lf.pack(side=tk.LEFT, padx=16)
        tk.Label(lf, text="🎬 稀饭视频工具箱", font=("微软雅黑", 13, "bold"),
                 bg=C["topbar"], fg=C["primary"]).pack(side=tk.LEFT)
        tk.Label(lf, text="  Pro", font=("微软雅黑", 13, "bold"),
                 bg=C["topbar"], fg=C["text3"]).pack(side=tk.LEFT)

        # 中: 搜索栏
        sf = tk.Frame(self.topbar, bg=C["topbar"])
        sf.pack(side=tk.LEFT, expand=True, padx=40)
        search_bg = tk.Frame(sf, bg="#F3F4F6")
        search_bg.pack(fill=tk.X)
        tk.Label(search_bg, text="🔍", font=("微软雅黑", 11), bg="#F3F4F6", fg=C["text3"]).pack(side=tk.LEFT, padx=(10,4))
        self.search_var = tk.StringVar()
        se = tk.Entry(search_bg, textvariable=self.search_var, font=("微软雅黑", 10),
                      bg="#F3F4F6", relief="flat", fg=C["text2"], insertbackground=C["text3"])
        se.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
        se.insert(0, "搜索视频、功能、历史记录...")
        se.bind("<FocusIn>", lambda e: se.delete(0,tk.END) if se.get().startswith("搜索") else None)

        # 右: 状态
        rf = tk.Frame(self.topbar, bg=C["topbar"])
        rf.pack(side=tk.RIGHT, padx=16)
        self.lbl_gpu = tk.Label(rf, text="🎮 GPU: OK", font=("微软雅黑", 9),
                                bg=C["topbar"], fg=C["success"])
        self.lbl_gpu.pack(side=tk.LEFT, padx=8)
        self.lbl_speed = tk.Label(rf, text="⬇ 0 MB/s", font=("Consolas", 10, "bold"),
                                  bg=C["topbar"], fg=C["primary"])
        self.lbl_speed.pack(side=tk.LEFT, padx=8)
        tk.Label(rf, text="🌙", font=("微软雅黑", 12), bg=C["topbar"],
                 fg=C["text3"], cursor="hand2").pack(side=tk.LEFT, padx=6)
        tk.Label(rf, text="⚙️", font=("微软雅黑", 12), bg=C["topbar"],
                 fg=C["text3"], cursor="hand2").pack(side=tk.LEFT, padx=6)

        # ── 中间区域 ──
        mid = tk.Frame(self.main, bg=C["bg"])
        mid.pack(fill=tk.BOTH, expand=True)

        # 左侧导航
        self.sidebar = tk.Frame(mid, bg=C["sidebar"], width=220)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        self._indicator = tk.Frame(self.sidebar, bg=C["primary"], width=3, height=36)
        self._ind_target_y = 50

        nav_scroll = tk.Frame(self.sidebar, bg=C["sidebar"])
        nav_scroll.pack(fill=tk.BOTH, expand=True, pady=(8,0))

        for item in self.NAV:
            if item is None:
                tk.Frame(nav_scroll, bg=C["border"], height=1).pack(fill=tk.X, padx=16, pady=6)
                continue
            icon, text, pid, group = item
            is_header = pid is None
            is_sub = icon == "  "

            f = tk.Frame(nav_scroll, bg=C["sidebar"], cursor="hand2" if not is_header else "")
            f.pack(fill=tk.X, padx=8, pady=1)
            pad = 28 if is_sub else 10
            fg = C["text3"] if is_header else C["text"]
            fs = ("微软雅黑", 9, "bold") if is_header else ("微软雅黑", 10)
            lbl = tk.Label(f, text=f"{icon}{text}", font=fs, bg=C["sidebar"],
                           fg=fg, anchor="w", padx=pad, pady=9 if is_sub else 11)
            lbl.pack(fill=tk.X)

            if not is_header and pid:
                for w in (f, lbl):
                    w.bind("<Enter>", lambda e,fr=f,p=pid: self._nav_hov(fr,p,True))
                    w.bind("<Leave>", lambda e,fr=f,p=pid: self._nav_hov(fr,p,False))
                    w.bind("<ButtonPress-1>", lambda e,p=pid: self.switch_page(p))
                self.nav_btns[pid] = f

        # 内容区
        self.content = tk.Frame(mid, bg=C["bg"])
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # ── 底部状态栏 ──
        self.bottombar = tk.Frame(self.main, bg=C["bottombar"], height=30)
        self.bottombar.pack(fill=tk.X, side=tk.BOTTOM)
        self.bottombar.pack_propagate(False)
        self.lbl_status_left = tk.Label(self.bottombar, text="就绪", font=("微软雅黑", 9),
                                        bg=C["bottombar"], fg=C["text3"])
        self.lbl_status_left.pack(side=tk.LEFT, padx=16)
        self.lbl_status_right = tk.Label(self.bottombar, text="v2.0 Pro · Python 3.12 · FFmpeg",
                                         font=("微软雅黑", 9), bg=C["bottombar"], fg=C["text3"])
        self.lbl_status_right.pack(side=tk.RIGHT, padx=16)

        # 指示器最后放置
        self._indicator.place(x=0, y=50)

    def _p_loop(self):
        self.particles.w = self.root.winfo_width()
        self.particles.h = self.root.winfo_height()
        self.particles.update()
        self.root.after(60, self._p_loop)

    def _nav_hov(self, frame, pid, enter):
        if self.current_page == pid: return
        frame.configure(bg=C["primary_light"] if enter else C["sidebar"])
        for ch in frame.winfo_children():
            try: ch.configure(bg=C["primary_light"] if enter else C["sidebar"])
            except: pass

    def _startup_anim(self):
        self.sidebar.place(x=-220, y=0, relheight=1)
        self._slide(0)

    def _slide(self, step):
        if step <= 20:
            x = -220 + int(220 * (step/20))
            self.sidebar.place(x=x, y=0, relheight=1)
            self.root.after(12, lambda: self._slide(step+1))
        else:
            self.sidebar.place_forget()
            self.sidebar.pack(side=tk.LEFT, fill=tk.Y, before=self.content)
            self.switch_page("dashboard")

    def _init_pages(self):
        page_map = {
            "dashboard":   ("pages.dashboard",    "DashboardPage"),
            "download":    ("pages.video_download","DownloadPage"),
            "batch_dl":    ("pages.video_download","DownloadPage"),
            "queue":       ("pages.video_download","DownloadPage"),
            "history":     ("pages.video_download","DownloadPage"),
            "video_proc":  ("pages.video_process", "VideoProcessPage"),
            "video_split": ("pages.video_split",   "VideoSplitPage"),
            "video_merge": ("pages.video_merge",   "VideoMergePage"),
            "compress":    ("pages.video_compress","CompressPage"),
            "convert":     ("pages.format_convert","ConvertPage"),
            "video_frame": ("pages.video_frame",   "VideoFramePage"),
            "pip":         ("pages.pip",           "PiPPage"),
            "local_play":  ("pages.pip",           "PiPPage"),
            "ai_sub":      ("pages.ai_subtitle",   "AISubtitlePage"),
            "ai_wm":       ("pages.ai_watermark",  "AIWatermarkPage"),
            "ai_cover":    ("pages.ai_cover",      "AICoverPage"),
            "settings":    ("pages.settings",      "SettingsPage"),
            "about":       ("pages.about",         "AboutPage"),
        }
        for pid, (mod, cls) in page_map.items():
            try:
                import importlib
                m = importlib.import_module(mod)
                p = getattr(m, cls)(self.content, C)
                p.frame.place(x=0,y=0,relwidth=1,relheight=1)
                p.frame.lower()
                self.pages[pid] = p
            except Exception as e:
                f = tk.Frame(self.content, bg=C["bg"])
                tk.Label(f, text=f"⚠️ {pid}: {e}", font=("微软雅黑", 11),
                         bg=C["bg"], fg=C["danger"]).pack(expand=True)
                self.pages[pid] = type('P',{'frame':f,'show':lambda s:None,'hide':lambda s:None})()

    def switch_page(self, pid):
        if pid == self.current_page: return
        if self.current_page and self.current_page in self.pages:
            self.pages[self.current_page].frame.lower()
        for nid, btn in self.nav_btns.items():
            sel = nid == pid
            btn.configure(bg=C["sidebar_sel"] if sel else C["sidebar"])
            for ch in btn.winfo_children():
                try: ch.configure(bg=C["sidebar_sel"] if sel else C["sidebar"],
                                  fg=C["primary"] if sel else C["text"])
                except: pass
        if pid in self.nav_btns:
            self._ind_target_y = self.nav_btns[pid].winfo_y()
            self._move_ind()
        if pid in self.pages:
            self.pages[pid].frame.lift()
            self._fade(self.pages[pid].frame, 0)
        self.current_page = pid
        names = {"dashboard":"首页","download":"视频下载","video_proc":"视频处理",
                 "video_split":"视频分割","video_merge":"视频合并","compress":"视频压缩",
                 "convert":"格式转换","video_frame":"视频套框","pip":"画中画","ai_sub":"AI字幕","ai_wm":"AI去水印",
                 "ai_cover":"AI封面","settings":"设置","about":"关于"}
        self.lbl_status_left.config(text=f"当前: {names.get(pid, pid)}")

    def _move_ind(self):
        cur = self._indicator.winfo_y()
        diff = self._ind_target_y - cur
        if abs(diff) < 2: self._indicator.place(y=self._ind_target_y); return
        self._indicator.place(y=cur + diff*0.25)
        self.root.after(16, self._move_ind)

    def _fade(self, w, s):
        if s >= 8: return
        w.lift()
        self.root.after(20, lambda: self._fade(w, s+1))

if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except: pass
    try:
        from tkinterdnd2 import TkinterDnD
        root = TkinterDnD.Tk()
    except ImportError:
        root = tk.Tk()
    App(root)
    root.mainloop()
