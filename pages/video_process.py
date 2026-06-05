#!/usr/bin/env python3
"""视频处理页面"""
import os, subprocess, json, tkinter as tk
from tkinter import filedialog, ttk
import threading

class VideoProcessPage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self.video_files = []
        self.output_dir = None
        self._build()

    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton

        # 顶部工具栏
        bar = tk.Frame(self.frame, bg=C["card"], height=48)
        bar.pack(fill=tk.X, padx=0, pady=0)
        bar.pack_propagate(False)
        GlowButton(bar, "📂 导入视频", self._import, "primary", 120, 36).pack(side=tk.LEFT, padx=8, pady=6)
        GlowButton(bar, "📁 导入文件夹", self._import_folder, "secondary", 120, 36).pack(side=tk.LEFT, padx=4, pady=6)
        GlowButton(bar, "💾 输出目录", self._choose_out, "secondary", 110, 36).pack(side=tk.LEFT, padx=4, pady=6)
        self.lbl_out = tk.Label(bar, text="未选择", font=("微软雅黑", 9), bg=C["card"], fg=C["text3"])
        self.lbl_out.pack(side=tk.LEFT, padx=8)
        gpu = "✅ NVENC H265" if self._check_gpu() else "⚠ CPU"
        tk.Label(bar, text=gpu, font=("微软雅黑", 9, "bold"), bg=C["card"],
                 fg=C["success"] if self._check_gpu() else C["warning"]).pack(side=tk.RIGHT, padx=12)

        # 主体: 左列表 + 右设置
        paned = tk.PanedWindow(self.frame, orient=tk.HORIZONTAL, bg=C["bg"])
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # 左: 视频列表
        left = tk.Frame(paned, bg=C["bg"])
        paned.add(left, minsize=350)

        lf = tk.LabelFrame(left, text="  📋 视频列表  ", font=("微软雅黑", 9, "bold"))
        lf.pack(fill=tk.BOTH, expand=True, pady=(0,4))
        self.listbox = tk.Listbox(lf, font=("Consolas", 9), selectmode=tk.EXTENDED)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        bf = tk.Frame(lf); bf.pack(fill=tk.X, padx=4, pady=2)
        GlowButton(bf, "删除选中", self._remove, "danger", 90, 30).pack(side=tk.LEFT, padx=2)
        GlowButton(bf, "清空", self._clear, "secondary", 70, 30).pack(side=tk.LEFT, padx=2)
        self.lbl_count = tk.Label(bf, text="0 个", font=("微软雅黑", 9), fg=C["text3"])
        self.lbl_count.pack(side=tk.RIGHT, padx=4)

        # 进度
        lf2 = tk.LabelFrame(left, text="  📊 进度  ", font=("微软雅黑", 9, "bold"))
        lf2.pack(fill=tk.X)
        from main import GlowProgress
        self.progress = GlowProgress(lf2, width=300, height=18)
        self.progress.pack(fill=tk.X, padx=8, pady=6)
        self.log_text = tk.Text(lf2, height=5, font=("Consolas", 8), wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # 右: 设置Notebook
        right = tk.Frame(paned, bg=C["bg"], width=300)
        paned.add(right, minsize=280)
        nb = ttk.Notebook(right)
        nb.pack(fill=tk.BOTH, expand=True)

        # Tab: 基本
        t1 = tk.Frame(nb); nb.add(t1, text=" 基本 ")
        for label, var_name in [("片头","intro"),("片尾","outro")]:
            f = tk.LabelFrame(t1, text=label, padx=6, pady=4)
            f.pack(fill=tk.X, padx=6, pady=4)
            r = tk.Frame(f); r.pack(fill=tk.X)
            setattr(self, f"{var_name}_path", None)
            GlowButton(r, "选择", lambda v=var_name: self._pick(v), "secondary", 70, 28).pack(side=tk.RIGHT)
            setattr(self, f"lbl_{var_name}", tk.Label(r, text="未选择", fg="gray"))
            getattr(self, f"lbl_{var_name}").pack(side=tk.LEFT, padx=4)

        # Tab: 画质
        t2 = tk.Frame(nb); nb.add(t2, text=" 画质 ")
        self.quality = tk.StringVar(value="1080P 5Mbps")
        for q in ["保持原画质","4K 15Mbps","1080P 5Mbps","720P 2Mbps","自定义"]:
            tk.Radiobutton(t2, text=q, variable=self.quality, value=q).pack(anchor="w", padx=10, pady=2)

        # Tab: B站
        t3 = tk.Frame(nb); nb.add(t3, text=" B站 ")
        self.bili_vars = {}
        for text in ["加黑边框","画面微缩放","轻微变速","镜像翻转","黑屏片头"]:
            v = tk.BooleanVar(value=False)
            tk.Checkbutton(t3, text=text, variable=v).pack(anchor="w", padx=10, pady=2)
            self.bili_vars[text] = v

        # 底部
        bf = tk.Frame(self.frame, bg=C["bg"])
        bf.pack(fill=tk.X, padx=8, pady=(0,8))
        GlowButton(bf, "🚀 开始处理", self._start, "success", 140, 44).pack(side=tk.LEFT, padx=4)

    def _check_gpu(self):
        try:
            r = subprocess.run(['ffmpeg','-encoders'], capture_output=True, text=True, timeout=5)
            return 'hevc_nvenc' in r.stdout
        except: return False

    def _import(self):
        files = filedialog.askopenfilenames(filetypes=[("视频","*.mp4 *.avi *.mov *.mkv")])
        for f in files:
            if f not in self.video_files:
                self.video_files.append(f)
                self.listbox.insert(tk.END, os.path.basename(f))
        self.lbl_count.config(text=f"{len(self.video_files)} 个")

    def _import_folder(self):
        d = filedialog.askdirectory()
        if not d: return
        exts = ('.mp4','.avi','.mov','.mkv','.flv')
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(exts):
                fp = os.path.join(d, f)
                if fp not in self.video_files:
                    self.video_files.append(fp)
                    self.listbox.insert(tk.END, f)
        self.lbl_count.config(text=f"{len(self.video_files)} 个")

    def _remove(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i); self.video_files.pop(i)
        self.lbl_count.config(text=f"{len(self.video_files)} 个")

    def _clear(self):
        self.video_files.clear(); self.listbox.delete(0,tk.END)
        self.lbl_count.config(text="0 个")

    def _choose_out(self):
        p = filedialog.askdirectory()
        if p: self.output_dir=p; self.lbl_out.config(text=p, fg="black")

    def _pick(self, which):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.avi *.mov *.mkv")])
        if p:
            setattr(self, f"{which}_path", p)
            getattr(self, f"lbl_{which}").config(text=os.path.basename(p), fg="black")

    def _start(self):
        if not self.video_files: return
        if not self.output_dir: return
        self.log_text.delete(1.0, tk.END)
        threading.Thread(target=self._process, daemon=True).start()

    def _process(self):
        self._log("开始处理...")
        for i, f in enumerate(self.video_files):
            out = os.path.join(self.output_dir, os.path.basename(f))
            cmd = ['ffmpeg','-y','-i',f,'-c:v','libx265','-crf','23','-c:a','flac','-pix_fmt','yuv420p',out]
            self._log(f"[{i+1}/{len(self.video_files)}] {os.path.basename(f)}")
            try:
                subprocess.run(cmd, capture_output=True, timeout=7200)
                self._log(f"  ✓ 完成")
            except Exception as e:
                self._log(f"  ✗ {e}")
            self.frame.after(0, lambda p=(i+1)/len(self.video_files)*100: self.progress.set(p))
        self._log("全部完成!")

    def _log(self, msg):
        self.frame.after(0, lambda: (self.log_text.insert(tk.END, msg+"\n"), self.log_text.see(tk.END)))
