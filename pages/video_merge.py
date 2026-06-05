#!/usr/bin/env python3
"""视频合并"""
import tkinter as tk
from tkinter import filedialog
import subprocess, os, tempfile, threading

class VideoMergePage:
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
        GlowButton(bar, "➕ 添加视频", self._add, "primary", 120, 36).pack(side=tk.LEFT, padx=8, pady=6)
        GlowButton(bar, "🗑 清空", self._clear, "secondary", 80, 36).pack(side=tk.LEFT, padx=4, pady=6)

        lf = tk.LabelFrame(self.frame, text="  📋 待合并列表（按顺序从上到下）  ", font=("微软雅黑", 9, "bold"))
        lf.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
        self.listbox = tk.Listbox(lf, font=("微软雅黑", 10), selectmode=tk.EXTENDED)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        bf = tk.Frame(lf); bf.pack(fill=tk.X, padx=4, pady=2)
        GlowButton(bf, "⬆ 上移", lambda: self._move(-1), "secondary", 80, 28).pack(side=tk.LEFT, padx=2)
        GlowButton(bf, "⬇ 下移", lambda: self._move(1), "secondary", 80, 28).pack(side=tk.LEFT, padx=2)
        GlowButton(bf, "删除选中", self._remove, "danger", 80, 28).pack(side=tk.LEFT, padx=2)

        bf = tk.Frame(self.frame, bg=C["bg"])
        bf.pack(fill=tk.X, padx=16, pady=8)
        GlowButton(bf, "🔗 开始合并", self._merge, "success", 140, 44).pack(side=tk.LEFT)
        self.lbl_status = tk.Label(bf, text="就绪", font=("微软雅黑", 10), bg=C["bg"], fg=C["text2"])
        self.lbl_status.pack(side=tk.LEFT, padx=16)

    def _add(self):
        files = filedialog.askopenfilenames(filetypes=[("视频","*.mp4 *.mkv *.avi")])
        for f in files:
            self.files.append(f); self.listbox.insert(tk.END, os.path.basename(f))

    def _clear(self): self.files.clear(); self.listbox.delete(0,tk.END)

    def _move(self, d):
        sel = self.listbox.curselection()
        if not sel: return
        i = sel[0]; j = i+d
        if 0<=j<len(self.files):
            self.files[i], self.files[j] = self.files[j], self.files[i]
            self.listbox.delete(0, tk.END)
            for f in self.files: self.listbox.insert(tk.END, os.path.basename(f))
            self.listbox.selection_set(j)

    def _remove(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i); self.files.pop(i)

    def _merge(self):
        if len(self.files)<2: return
        out = filedialog.asksaveasfilename(defaultextension=".mp4")
        if not out: return
        self.lbl_status.config(text="合并中...")
        threading.Thread(target=self._do_merge, args=(out,), daemon=True).start()

    def _do_merge(self, out):
        lf = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8')
        for f in self.files:
            safe_f = f.replace("'", "'\\''").replace(os.sep, "/")
            lf.write(f"file '{safe_f}'\n")
        lf.close()
        cmd = ['ffmpeg','-y','-f','concat','-safe','0','-i',lf.name,'-c','copy',out]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
        os.remove(lf.name)
        self.frame.after(0, lambda: self.lbl_status.config(
            text="✅ 合并完成!" if r.returncode==0 else f"❌ 失败: {r.stderr[:100]}"))
