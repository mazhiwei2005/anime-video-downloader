#!/usr/bin/env python3
"""格式转换"""
import tkinter as tk
from tkinter import filedialog, ttk
import subprocess, os, threading

class ConvertPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self.files = []; self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton

        bar = tk.Frame(self.frame, bg=C["card"], height=48)
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        GlowButton(bar, "📂 添加文件", self._add, "primary", 120, 36).pack(side=tk.LEFT, padx=8, pady=6)

        sf = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        sf.pack(fill=tk.X, padx=16, pady=8)
        tk.Label(sf, text="🔄 转换设置", font=("微软雅黑", 12, "bold"), bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="目标格式:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.fmt = tk.StringVar(value="MP4")
        ttk.Combobox(r, textvariable=self.fmt, values=["MP4","MKV","AVI","MOV","WebM","FLV","GIF"], width=10, state="readonly").pack(side=tk.LEFT, padx=10)

        self.listbox = tk.Listbox(self.frame, font=("微软雅黑", 10), height=8)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=16, pady=4)
        GlowButton(self.frame, "🔄 开始转换", self._go, "success", 140, 44).pack(padx=16, pady=8, anchor="w")

    def _add(self):
        files = filedialog.askopenfilenames(filetypes=[("视频","*.mp4 *.mkv *.avi *.mov *.webm *.flv")])
        for f in files:
            self.files.append(f); self.listbox.insert(tk.END, os.path.basename(f))

    def _go(self):
        if not self.files: return
        out_dir = filedialog.askdirectory()
        if not out_dir: return
        threading.Thread(target=self._run, args=(out_dir,), daemon=True).start()

    def _run(self, out_dir):
        ext_map = {"MP4":".mp4","MKV":".mkv","AVI":".avi","MOV":".mov","WebM":".webm","FLV":".flv","GIF":".gif"}
        ext = ext_map.get(self.fmt.get(), ".mp4")
        for f in self.files:
            out = os.path.join(out_dir, os.path.splitext(os.path.basename(f))[0]+ext)
            cmd = ['ffmpeg','-y','-i',f,'-c','copy',out]
            subprocess.run(cmd, capture_output=True, timeout=3600)
