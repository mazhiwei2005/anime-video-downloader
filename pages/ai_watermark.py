#!/usr/bin/env python3
"""🧹 AI去水印 - 使用delogo滤镜或裁剪去除水印"""
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os, subprocess, threading, json, re

class AIWatermarkPage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton, GlowProgress

        tk.Label(self.frame, text="🧹 AI去水印", font=("微软雅黑", 16, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=24, pady=(20,4))
        tk.Label(self.frame, text="使用 ffmpeg delogo 滤镜或裁剪方式去除视频水印",
                 font=("微软雅黑", 10), bg=C["bg"], fg=C["text2"]).pack(anchor="w", padx=24, pady=(0,16))

        # ── 视频选择 ──
        card = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=24, pady=(0,12))

        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="视频文件:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.file_var = tk.StringVar()
        tk.Entry(r, textvariable=self.file_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "选择", self._pick, "secondary", 70, 28).pack(side=tk.LEFT)

        # ── 去水印方式 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=8)
        tk.Label(r, text="方式:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.method = tk.StringVar(value="delogo")
        tk.Radiobutton(r, text="Delogo模糊", variable=self.method, value="delogo",
                       font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)
        tk.Radiobutton(r, text="裁剪去除", variable=self.method, value="crop",
                       font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)
        tk.Radiobutton(r, text="遮盖覆盖", variable=self.method, value="overlay",
                       font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)

        # ── 水印位置 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="位置:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.position = tk.StringVar(value="top_right")
        positions = [("右上角", "top_right"), ("左上角", "top_left"), 
                     ("右下角", "bottom_right"), ("左下角", "bottom_left"), ("自定义", "custom")]
        for text, val in positions:
            tk.Radiobutton(r, text=text, variable=self.position, value=val,
                          font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=4)

        # ── 自定义坐标 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="X:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.x_var = tk.IntVar(value=0)
        tk.Entry(r, textvariable=self.x_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat", width=6).pack(side=tk.LEFT, padx=4)
        tk.Label(r, text="Y:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(8,0))
        self.y_var = tk.IntVar(value=0)
        tk.Entry(r, textvariable=self.y_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat", width=6).pack(side=tk.LEFT, padx=4)
        tk.Label(r, text="W:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(8,0))
        self.w_var = tk.IntVar(value=120)
        tk.Entry(r, textvariable=self.w_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat", width=6).pack(side=tk.LEFT, padx=4)
        tk.Label(r, text="H:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(8,0))
        self.h_var = tk.IntVar(value=60)
        tk.Entry(r, textvariable=self.h_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat", width=6).pack(side=tk.LEFT, padx=4)

        # ── 输出设置 ──
        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="编码:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.codec = tk.StringVar(value="h265")
        ttk.Combobox(r, textvariable=self.codec, values=["h264", "h265", "copy"], width=8, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="CRF:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.crf = tk.IntVar(value=18)
        ttk.Spinbox(r, from_=0, to=51, textvariable=self.crf, width=5).pack(side=tk.LEFT, padx=8)

        # ── 进度 ──
        self.progress = GlowProgress(self.frame, width=600, height=18)
        self.progress.pack(fill=tk.X, padx=24, pady=8)

        # ── 按钮 ──
        btn = tk.Frame(self.frame, bg=C["bg"])
        btn.pack(fill=tk.X, padx=24, pady=8, anchor="w")
        GlowButton(btn, "🧹 开始处理", self._go, "success", 130, 40).pack(side=tk.LEFT)
        GlowButton(btn, "👁 预览位置", self._preview, "secondary", 110, 40).pack(side=tk.LEFT, padx=8)

        # ── 日志 ──
        self.log_text = tk.Text(self.frame, height=10, font=("Consolas", 9), bg="#F6F8FA")
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,16))

    def _pick(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi *.flv *.mov")])
        if p: 
            self.file_var.set(p)
            self._detect_resolution()

    def _detect_resolution(self):
        """自动检测视频分辨率"""
        try:
            cmd = f'ffprobe -v quiet -select_streams v:0 -show_entries stream=width,height -of json "{self.file_var.get()}"'
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            info = json.loads(r.stdout)
            w = info["streams"][0]["width"]
            h = info["streams"][0]["height"]
            self._log(f"📐 视频分辨率: {w}x{h}")
            # 自动设置右上角水印位置
            if self.position.get() != "custom":
                self.x_var.set(w - 150)
                self.y_var.set(10)
                self.w_var.set(130)
                self.h_var.set(50)
        except: pass

    def _get_position(self):
        """根据选择计算水印坐标"""
        if self.position.get() == "custom":
            return self.x_var.get(), self.y_var.get(), self.w_var.get(), self.h_var.get()
        
        # 需要获取视频分辨率
        try:
            cmd = f'ffprobe -v quiet -select_streams v:0 -show_entries stream=width,height -of json "{self.file_var.get()}"'
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            info = json.loads(r.stdout)
            vw, vh = info["streams"][0]["width"], info["streams"][0]["height"]
        except:
            vw, vh = 1920, 1080

        w, h = self.w_var.get(), self.h_var.get()
        pos = self.position.get()
        if pos == "top_right": return vw - w - 20, 10, w, h
        elif pos == "top_left": return 20, 10, w, h
        elif pos == "bottom_right": return vw - w - 20, vh - h - 10, w, h
        elif pos == "bottom_left": return 20, vh - h - 10, w, h
        return 0, 0, w, h

    def _preview(self):
        """预览水印位置（截取一帧标注）"""
        if not self.file_var.get():
            messagebox.showwarning("提示", "请先选择视频"); return
        
        x, y, w, h = self._get_position()
        out = os.path.join(os.path.dirname(self.file_var.get()), "preview_watermark.jpg")
        # 截图并在水印位置画红色框
        cmd = f'ffmpeg -y -ss 5 -i "{self.file_var.get()}" -vframes 1 -vf "drawbox=x={x}:y={y}:w={w}:h={h}:color=red@0.5:t=3" "{out}"'
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            self._log(f"📍 水印位置: ({x},{y}) 大小: {w}x{h}")
            self._log(f"  预览图: {out}")
            os.startfile(out)
        else:
            self._log(f"❌ 预览失败")

    def _go(self):
        if not self.file_var.get():
            messagebox.showwarning("提示", "请先选择视频"); return
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            video = self.file_var.get()
            base, ext = os.path.splitext(video)
            out = f"{base}_去水印{ext}"
            
            x, y, w, h = self._get_position()
            method = self.method.get()
            codec = self.codec.get()
            crf = self.crf.get()

            if method == "delogo":
                # delogo 滤镜 - 模糊水印区域
                vf = f"delogo=x={x}:y={y}:w={w}:h={h}:show=0"
                self._log(f"⏳ Delogo模式: 区域({x},{y},{w},{h})")
            elif method == "crop":
                # 裁剪 - 直接裁掉水印区域（假设水印在右上角）
                vf = f"crop=iw-{w}:ih-{h}:0:{h}"
                self._log(f"⏳ 裁剪模式: 去掉右侧{w}px 上方{h}px")
            else:
                # 遮盖 - 用黑色/模糊块覆盖
                vf = f"drawbox=x={x}:y={y}:w={w}:h={h}:color=black@1:t=fill"
                self._log(f"⏳ 遮盖模式: 黑色覆盖({x},{y},{w},{h})")

            if codec == "copy":
                cmd = f'ffmpeg -y -i "{video}" -vf "{vf}" -c:a copy "{out}"'
            elif codec == "h265":
                cmd = f'ffmpeg -y -i "{video}" -vf "{vf}" -c:v libx265 -crf {crf} -preset fast -c:a aac "{out}"'
            else:
                cmd = f'ffmpeg -y -i "{video}" -vf "{vf}" -c:v libx264 -crf {crf} -preset fast -c:a aac "{out}"'

            self._log(f"⏳ 开始处理...")
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=7200)
            
            if r.returncode == 0:
                size = os.path.getsize(out) / 1024 / 1024
                self._log(f"✅ 完成! {out} ({size:.1f}MB)")
                self.frame.after(0, lambda: self.progress.set(100))
            else:
                self._log(f"❌ 失败: {r.stderr[:200]}")

        except Exception as e:
            self._log(f"❌ 失败: {e}")

    def _log(self, msg):
        self.frame.after(0, lambda: (self.log_text.insert(tk.END, msg + "\n"), self.log_text.see(tk.END)))
