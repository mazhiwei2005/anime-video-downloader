#!/usr/bin/env python3
"""视频压缩"""
import tkinter as tk
from tkinter import filedialog
import subprocess, os, threading
from tkinter import ttk

class CompressPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self.files = []; self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton, GlowProgress

        bar = tk.Frame(self.frame, bg=C["card"], height=48)
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        GlowButton(bar, "📂 添加视频", self._add, "primary", 120, 36).pack(side=tk.LEFT, padx=8, pady=6)
        GlowButton(bar, "💾 输出目录", self._out, "secondary", 110, 36).pack(side=tk.LEFT, padx=4, pady=6)
        self.lbl_out = tk.Label(bar, text="未选择", font=("微软雅黑", 9), bg=C["card"], fg=C["text3"])
        self.lbl_out.pack(side=tk.LEFT, padx=8)

        # 设置
        sf = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        sf.pack(fill=tk.X, padx=16, pady=8)
        tk.Label(sf, text="📦 压缩设置", font=("微软雅黑", 12, "bold"), bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="质量 CRF:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.crf = tk.IntVar(value=28)
        tk.Scale(r, from_=18, to=35, orient=tk.HORIZONTAL, variable=self.crf, length=300).pack(side=tk.LEFT, padx=10)
        tk.Label(r, text="(18=高质量 28=平衡 35=小文件)", font=("微软雅黑", 9), bg=C["card"], fg=C["text3"]).pack(side=tk.LEFT)

        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="编码器:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.encoder = tk.StringVar(value="H265 (推荐)")
        ttk.Combobox(r, textvariable=self.encoder, values=["H265 (推荐)","H264","AV1"], width=15, state="readonly").pack(side=tk.LEFT, padx=10)

        # 列表+进度
        self.listbox = tk.Listbox(self.frame, font=("微软雅黑", 10), height=6)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=16, pady=4)
        self.progress = GlowProgress(self.frame, width=600, height=18)
        self.progress.pack(fill=tk.X, padx=16, pady=4)
        GlowButton(self.frame, "🚀 开始压缩", self._go, "success", 140, 44).pack(padx=16, pady=8, anchor="w")

    def _add(self):
        files = filedialog.askopenfilenames(filetypes=[("视频","*.mp4 *.mkv *.avi")])
        for f in files:
            self.files.append(f); self.listbox.insert(tk.END, os.path.basename(f))

    def _out(self):
        p = filedialog.askdirectory()
        if p: self.output_dir=p; self.lbl_out.config(text=p, fg="black")

    def _go(self):
        if not self.files or not hasattr(self, 'output_dir'): return
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        crf = self.crf.get()
        for i, f in enumerate(self.files):
            out = os.path.join(self.output_dir, "compressed_"+os.path.basename(f))
            cmd = ['ffmpeg','-y','-i',f,'-c:v','libx265','-crf',str(crf),'-preset','fast','-c:a','flac',out]
            subprocess.run(cmd, capture_output=True, timeout=7200)
            self.frame.after(0, lambda p=(i+1)/len(self.files)*100: self.progress.set(p))
