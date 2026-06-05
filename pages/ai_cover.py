#!/usr/bin/env python3
"""🎨 AI封面生成 - 从视频提取关键帧或生成封面"""
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os, subprocess, threading, json, tempfile

class AICoverPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton, GlowProgress

        tk.Label(self.frame, text="🎨 AI封面生成", font=("微软雅黑", 16, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=24, pady=(20,4))
        tk.Label(self.frame, text="从视频提取关键帧 / 截取指定时间点 / 生成缩略图",
                 font=("微软雅黑", 10), bg=C["bg"], fg=C["text2"]).pack(anchor="w", padx=24, pady=(0,16))

        # ── 视频选择 ──
        card = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=24, pady=(0,12))

        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="视频文件:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.file_var = tk.StringVar()
        tk.Entry(r, textvariable=self.file_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "选择", self._pick, "secondary", 70, 28).pack(side=tk.LEFT)

        # ── 生成模式 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="模式:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.mode = tk.StringVar(value="keyframe")
        modes = [("关键帧提取", "keyframe"), ("指定时间截图", "time"), ("均匀N帧", "interval"), ("最大变化帧", "scene")]
        for text, val in modes:
            tk.Radiobutton(r, text=text, variable=self.mode, value=val,
                          font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)

        # ── 时间/数量设置 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="截图时间:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.time_var = tk.StringVar(value="00:00:05")
        tk.Entry(r, textvariable=self.time_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat", width=12).pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="格式: HH:MM:SS", font=("微软雅黑", 9), bg=C["card"], fg="#999").pack(side=tk.LEFT, padx=4)
        tk.Label(r, text="数量:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.count_var = tk.IntVar(value=6)
        ttk.Spinbox(r, from_=1, to=20, textvariable=self.count_var, width=5).pack(side=tk.LEFT, padx=8)

        # ── 输出设置 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="分辨率:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.resolution = tk.StringVar(value="1280x720")
        ttk.Combobox(r, textvariable=self.resolution, values=["原始", "1920x1080", "1280x720", "640x360"], width=12, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="格式:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.fmt = tk.StringVar(value="jpg")
        ttk.Combobox(r, textvariable=self.fmt, values=["jpg", "png", "webp"], width=6, state="readonly").pack(side=tk.LEFT, padx=8)

        # ── 进度 ──
        self.progress = GlowProgress(self.frame, width=600, height=18)
        self.progress.pack(fill=tk.X, padx=24, pady=8)

        # ── 按钮 ──
        btn = tk.Frame(self.frame, bg=C["bg"])
        btn.pack(fill=tk.X, padx=24, pady=8, anchor="w")
        GlowButton(btn, "🎨 开始生成", self._go, "success", 130, 40).pack(side=tk.LEFT)
        GlowButton(btn, "📂 打开目录", self._open_dir, "secondary", 110, 40).pack(side=tk.LEFT, padx=8)

        # ── 预览 ──
        preview_frame = tk.Frame(self.frame, bg=C["card"], padx=12, pady=12)
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,16))
        self.preview_label = tk.Label(preview_frame, text="预览区\n选择视频后生成", font=("微软雅黑", 11),
                                      bg=C["card"], fg=C["text3"], justify="center")
        self.preview_label.pack(expand=True)

        # ── 日志 ──
        self.log_text = tk.Text(self.frame, height=5, font=("Consolas", 9), bg="#F6F8FA")
        self.log_text.pack(fill=tk.X, padx=24, pady=(0,16))

        self._out_dir = None

    def _pick(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi *.flv *.mov *.wmv")])
        if p: self.file_var.set(p)

    def _open_dir(self):
        if self._out_dir and os.path.exists(self._out_dir):
            os.startfile(self._out_dir)
        else:
            messagebox.showinfo("提示", "请先生成封面")

    def _go(self):
        if not self.file_var.get():
            messagebox.showwarning("提示", "请先选择视频"); return
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            video = self.file_var.get()
            base = os.path.splitext(os.path.basename(video))[0]
            self._out_dir = os.path.join(os.path.dirname(video), f"{base}_covers")
            os.makedirs(self._out_dir, exist_ok=True)

            mode = self.mode.get()
            fmt = self.fmt.get()
            res = self.resolution.get()
            vf = "" if res == "原始" else f"scale={res.replace('x',':')}"

            if mode == "time":
                self._extract_single(video, fmt, vf)
            elif mode == "interval":
                self._extract_interval(video, fmt, vf)
            elif mode == "scene":
                self._extract_scene(video, fmt, vf)
            else:  # keyframe
                self._extract_keyframes(video, fmt, vf)

        except Exception as e:
            self._log(f"❌ 失败: {e}")

    def _extract_single(self, video, fmt, vf):
        """截取指定时间点"""
        t = self.time_var.get()
        out = os.path.join(self._out_dir, f"cover_{t.replace(':','')}.{fmt}")
        vf_str = f"-vf {vf}" if vf else ""
        cmd = f'ffmpeg -y -ss {t} -i "{video}" -vframes 1 {vf_str} "{out}"'
        self._log(f"⏳ 截图: {t}")
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            self._log(f"✅ 完成: {out}")
            self.frame.after(0, lambda: self.progress.set(100))
        else:
            self._log(f"❌ 失败: {r.stderr[:200]}")

    def _extract_interval(self, video, fmt, vf):
        """均匀截取N帧"""
        count = self.count_var.get()
        duration = self._get_duration(video)
        if duration <= 0: self._log("❌ 无法获取视频时长"); return

        interval = duration / (count + 1)
        self._log(f"⏳ 均匀截取 {count} 帧...")

        for i in range(1, count + 1):
            t = interval * i
            out = os.path.join(self._out_dir, f"frame_{i:02d}.{fmt}")
            vf_str = f"-vf {vf}" if vf else ""
            cmd = f'ffmpeg -y -ss {t:.2f} -i "{video}" -vframes 1 {vf_str} "{out}"'
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                self._log(f"  帧{i}: {t:.1f}s ✓")
            progress = int(i / count * 100)
            self.frame.after(0, lambda p=progress: self.progress.set(p))

        self._log(f"✅ 完成! {count}帧 → {self._out_dir}")

    def _extract_scene(self, video, fmt, vf):
        """场景变化检测截帧"""
        count = self.count_var.get()
        self._log(f"⏳ 场景变化检测 (阈值0.3)...")
        vf_str = f"{vf}," if vf else ""
        out = os.path.join(self._out_dir, f"scene_%02d.{fmt}")
        cmd = f'ffmpeg -y -i "{video}" -vf "{vf_str}select=gt(scene\\,0.3)" -vsync vfr -frames:v {count} "{out}"'
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        files = [f for f in os.listdir(self._out_dir) if f.startswith("scene_")]
        if files:
            self._log(f"✅ 检测到 {len(files)} 个场景变化帧")
        else:
            self._log("⚠ 未检测到场景变化，尝试降低阈值")
        self.frame.after(0, lambda: self.progress.set(100))

    def _extract_keyframes(self, video, fmt, vf):
        """提取I帧关键帧"""
        self._log("⏳ 提取关键帧...")
        out = os.path.join(self._out_dir, f"key_%03d.{fmt}")
        vf_str = f"-vf {vf}" if vf else ""
        cmd = f'ffmpeg -y -i "{video}" -vf "select=eq(pict_type\\,I)" -vsync vfr {vf_str} "{out}"'
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        files = [f for f in os.listdir(self._out_dir) if f.startswith("key_")]
        if files:
            self._log(f"✅ 提取了 {len(files)} 个关键帧")
        else:
            self._log("⚠ 未找到关键帧")
        self.frame.after(0, lambda: self.progress.set(100))

    def _get_duration(self, video):
        try:
            cmd = f'ffprobe -v quiet -show_entries format=duration -of json "{video}"'
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            return float(json.loads(r.stdout)["format"]["duration"])
        except: return 0

    def _log(self, msg):
        self.frame.after(0, lambda: (self.log_text.insert(tk.END, msg + "\n"), self.log_text.see(tk.END)))
