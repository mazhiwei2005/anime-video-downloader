#!/usr/bin/env python3
"""画中画 / 视频叠加"""
import tkinter as tk
from tkinter import filedialog
import subprocess, os, json, threading

class PiPPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self.main_video = tk.StringVar()
        self.overlay_video = tk.StringVar()
        self.output_path = tk.StringVar()
        self.overlay_x = tk.StringVar(value="0")
        self.overlay_y = tk.StringVar(value="0")
        self.overlay_scale = tk.DoubleVar(value=30)
        self.remove_green = tk.BooleanVar(value=False)
        self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton

        # 预览区
        preview = tk.Frame(self.frame, bg="#1A1A2E", height=300)
        preview.pack(fill=tk.X, padx=16, pady=8)
        preview.pack_propagate(False)
        tk.Label(preview, text="🖥️ 视频预览区域", font=("微软雅黑", 16), bg="#1A1A2E", fg="#4A4A6A").pack(expand=True)

        # 设置
        sf = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        sf.pack(fill=tk.X, padx=16, pady=8)
        tk.Label(sf, text="🖼️ 画中画设置", font=("微软雅黑", 12, "bold"), bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        for label, var, cmd in [("本体视频", self.main_video, "sel_main"), ("叠加视频", self.overlay_video, "sel_ov")]:
            r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=3)
            tk.Label(r, text=label+":", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=10, anchor="w").pack(side=tk.LEFT)
            tk.Entry(r, textvariable=var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
            GlowButton(r, "选择", getattr(self, f"_{cmd}"), "secondary", 70, 28).pack(side=tk.LEFT)

        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=3)
        for label, var in [("X:", self.overlay_x), ("Y:", self.overlay_y)]:
            tk.Label(r, text=label, font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=(16,2))
            tk.Entry(r, textvariable=var, width=6, font=("Consolas", 10)).pack(side=tk.LEFT, padx=2)
        tk.Label(r, text="缩放:", font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=(16,2))
        tk.Scale(r, from_=10, to=100, orient=tk.HORIZONTAL, variable=self.overlay_scale, length=180).pack(side=tk.LEFT, padx=4)

        tk.Checkbutton(sf, text="去除绿幕", variable=self.remove_green, font=("微软雅黑", 10)).pack(anchor="w", pady=4)

        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=8)
        GlowButton(r, "🚀 开始叠加", self._go, "success", 140, 44).pack(side=tk.LEFT)
        self.lbl_status = tk.Label(r, text="就绪", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"])
        self.lbl_status.pack(side=tk.LEFT, padx=16)

    def _sel_main(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi")])
        if p: self.main_video.set(p)

    def _sel_ov(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi")])
        if p: self.overlay_video.set(p)

    def _go(self):
        if not self.main_video.get() or not self.overlay_video.get(): return
        out = filedialog.asksaveasfilename(defaultextension=".mp4")
        if not out: return
        self.output_path.set(out)
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        self.lbl_status.config(text="处理中...")
        m, o = self.main_video.get(), self.overlay_video.get()
        sc = self.overlay_scale.get()/100
        x, y = self.overlay_x.get(), self.overlay_y.get()
        vf = f"[1:v]scale=iw*{sc}:-1"
        if self.remove_green.get(): vf += ",chromakey=0x00FF00:0.15:0.05"
        vf += "[ov];[0:v][ov]overlay={x}:{y}"
        cmd = ['ffmpeg','-y','-i',m,'-i',o,'-filter_complex',vf,'-c:v','libx264','-crf','18','-c:a','copy','-shortest',self.output_path.get()]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
        self.frame.after(0, lambda: self.lbl_status.config(
            text="✅ 完成!" if r.returncode==0 else f"❌ {r.stderr[:100]}"))
