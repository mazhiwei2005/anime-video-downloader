#!/usr/bin/env python3
"""ℹ️ 关于软件 - 版本信息、更新日志、系统信息"""
import tkinter as tk
import os, platform, subprocess, json

class AboutPage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self._build()

    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C

        # ── 标题 ──
        tk.Label(self.frame, text="ℹ️ 关于软件", font=("微软雅黑", 16, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=24, pady=(20,4))

        # ── 软件信息卡片 ──
        card = tk.Frame(self.frame, bg=C["card"], padx=24, pady=20)
        card.pack(fill=tk.X, padx=24, pady=(0,12))

        tk.Label(card, text="稀饭视频工具箱 Pro", font=("微软雅黑", 20, "bold"),
                 bg=C["card"], fg="#2F7BFF").pack(anchor="w")
        tk.Label(card, text="Version 2.0.0  |  2026-05-18", font=("微软雅黑", 11),
                 bg=C["card"], fg=C["text2"]).pack(anchor="w", pady=(4,12))

        tk.Label(card, text="🎬 一站式视频处理工具箱，支持下载、处理、转换、压缩、字幕等多功能",
                 font=("微软雅黑", 10), bg=C["card"], fg=C["text"], wraplength=600, justify="left").pack(anchor="w", pady=(0,16))

        # ── 功能列表 ──
        features = [
            ("📥 视频下载", "稀饭动漫解析、并发下载、智能补齐、断点续传"),
            ("🎬 视频处理", "裁剪、旋转、滤镜、变速、音量调节"),
            ("🖼 视频套框", "画中画、边框、水印叠加、自定义模板"),
            ("✂️ 分割合并", "按时间/数量分割、多文件合并"),
            ("📦 视频压缩", "H264/H265压缩、码率调节、分辨率缩放"),
            ("🔄 格式转换", "MP4/MKV/AVI/WebM/GIF互转"),
            ("🤖 AI字幕", "faster-whisper语音识别、双语翻译"),
            ("🎨 AI封面", "关键帧提取、场景检测、指定时间截图"),
            ("🧹 AI去水印", "Delogo模糊、裁剪、遮盖多种方式"),
        ]

        feat_frame = tk.Frame(card, bg=C["card"])
        feat_frame.pack(fill=tk.X, pady=(0,16))
        for icon_title, desc in features:
            r = tk.Frame(feat_frame, bg=C["card"])
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=icon_title, font=("微软雅黑", 10, "bold"),
                    bg=C["card"], fg="#2F7BFF", width=14, anchor="w").pack(side=tk.LEFT)
            tk.Label(r, text=desc, font=("微软雅黑", 10),
                    bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)

        # ── 系统信息 ──
        sys_card = tk.LabelFrame(self.frame, text="💻 系统信息", font=("微软雅黑", 11, "bold"),
                                 bg=C["card"], fg=C["text"], padx=16, pady=12)
        sys_card.pack(fill=tk.X, padx=24, pady=(0,12))

        sys_info = self._get_sys_info()
        for key, val in sys_info.items():
            r = tk.Frame(sys_card, bg=C["card"])
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=f"{key}:", font=("微软雅黑", 10, "bold"),
                    bg=C["card"], fg=C["text2"], width=14, anchor="w").pack(side=tk.LEFT)
            tk.Label(r, text=str(val), font=("Consolas", 10),
                    bg=C["card"], fg=C["text"]).pack(side=tk.LEFT)

        # ── 更新日志 ──
        log_card = tk.LabelFrame(self.frame, text="📋 更新日志", font=("微软雅黑", 11, "bold"),
                                 bg=C["card"], fg=C["text"], padx=16, pady=12)
        log_card.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,12))

        changelog = """
v2.0.0 (2026-05-18) - 重大更新
  • 全新B站风格UI设计
  • 重构视频下载模块（并发/重试/补齐/ETA）
  • 新增AI字幕生成（faster-whisper + 双语翻译）
  • 新增AI封面生成（关键帧/场景检测）
  • 新增AI去水印（Delogo/裁剪/遮盖）
  • 新增视频套框工具
  • 修复所有已知bug

v1.0.0 (2026-05-17) - 初始版本
  • 基础视频处理功能
  • 稀饭动漫下载器
  • 格式转换、压缩、分割、合并
"""
        text = tk.Text(log_card, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat",
                      height=12, wrap="word")
        text.pack(fill=tk.BOTH, expand=True)
        text.insert("1.0", changelog.strip())
        text.config(state="disabled")

        # ── 底部 ──
        tk.Label(self.frame, text="Made with ❤️ by 稀饭动漫  |  Python + FFmpeg + faster-whisper",
                 font=("微软雅黑", 9), bg=C["bg"], fg="#999").pack(pady=(0,16))

    def _get_sys_info(self):
        """获取系统信息"""
        info = {}
        info["操作系统"] = f"{platform.system()} {platform.release()}"
        info["Python版本"] = platform.python_version()
        info["处理器"] = platform.processor() or "未知"
        info["机器架构"] = platform.machine()

        # GPU信息
        try:
            r = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader",
                             shell=True, capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                info["GPU"] = r.stdout.strip().split('\n')[0]
        except: info["GPU"] = "未检测到"

        # FFmpeg版本
        try:
            r = subprocess.run("ffmpeg -version", shell=True, capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                info["FFmpeg"] = r.stdout.split('\n')[0].replace("ffmpeg version ", "")
        except: info["FFmpeg"] = "未安装"

        # 项目路径
        info["安装路径"] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        return info
