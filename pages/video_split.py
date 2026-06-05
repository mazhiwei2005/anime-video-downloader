#!/usr/bin/env python3
"""视频分割 - 时间轴布局"""
import tkinter as tk
from tkinter import filedialog
import subprocess, os, threading

class VideoSplitPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton

        bar = tk.Frame(self.frame, bg=C["card"], height=48)
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        GlowButton(bar, "📂 打开视频", self._open, "primary", 120, 36).pack(side=tk.LEFT, padx=8, pady=6)
        self.lbl_file = tk.Label(bar, text="未打开文件", font=("微软雅黑", 9), bg=C["card"], fg=C["text3"])
        self.lbl_file.pack(side=tk.LEFT, padx=8)

        # 时间轴区域
        tl_frame = tk.Frame(self.frame, bg=C["card"], padx=16, pady=12)
        tl_frame.pack(fill=tk.X, padx=16, pady=8)
        tk.Label(tl_frame, text="⏱️ 时间轴", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        # 时间轴Canvas
        self.tl_canvas = tk.Canvas(tl_frame, height=80, bg="#1A1A2E", highlightthickness=0)
        self.tl_canvas.pack(fill=tk.X, pady=(0,8))
        self.tl_canvas.bind("<Button-1>", self._on_tl_click)

        # 分割点列表
        r = tk.Frame(tl_frame, bg=C["card"])
        r.pack(fill=tk.X)
        tk.Label(r, text="分割点:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.split_entries = []
        self._add_split_row(r)

        GlowButton(r, "➕ 添加", self._add_split, "secondary", 80, 30).pack(side=tk.LEFT, padx=8)

        # 底部
        bf = tk.Frame(self.frame, bg=C["bg"])
        bf.pack(fill=tk.X, padx=16, pady=8)
        GlowButton(bf, "✂️ 开始分割", self._do_split, "success", 140, 44).pack(side=tk.LEFT)

    def _open(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi")])
        if p: self.lbl_file.config(text=os.path.basename(p), fg="black"); self.file = p

    def _on_tl_click(self, e):
        pass

    def _add_split_row(self, parent):
        f = tk.Frame(parent, bg=self.C["card"])
        f.pack(fill=tk.X, pady=2)
        tk.Label(f, text="开始:", font=("微软雅黑", 10), bg=self.C["card"]).pack(side=tk.LEFT)
        start = tk.Entry(f, width=8, font=("Consolas", 10)); start.pack(side=tk.LEFT, padx=4); start.insert(0,"00:00:00")
        tk.Label(f, text="结束:", font=("微软雅黑", 10), bg=self.C["card"]).pack(side=tk.LEFT, padx=(8,0))
        end = tk.Entry(f, width=8, font=("Consolas", 10)); end.pack(side=tk.LEFT, padx=4); end.insert(0,"00:10:00")
        self.split_entries.append((start, end))

    def _add_split(self):
        self._add_split_row(self.tl_canvas.master)

    def _do_split(self):
        pass
