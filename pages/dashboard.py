#!/usr/bin/env python3
"""首页 Dashboard"""
import os, math, time, tkinter as tk
from tkinter import ttk

class DashboardPage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self._build()
        self._animate()
        self._refresh_stats()

    def show(self):
        self._refresh_stats()

    def hide(self): pass

    def _refresh_stats(self):
        """从共享文件读取下载统计"""
        import json
        stats_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "download_stats.json")
        try:
            if os.path.exists(stats_file):
                with open(stats_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
                today = time.strftime("%Y-%m-%d")
                today_count = stats.get("today_count", 0)
                today_date = stats.get("today_date", "")
                if today_date != today:
                    today_count = 0
                self.card_dl.set_value(str(today_count))
                self.card_total.set_value(f"{stats.get('total_eps', 0)} 个")
                self.card_speed.set_value(stats.get("last_speed", "0 MB/s"))
                # 更新最近任务
                if hasattr(self, '_tree'):
                    self._refresh_tree(stats.get("recent", []))
        except: pass

    def _refresh_tree(self, recent):
        """更新最近任务列表"""
        for item in self._tree.get_children():
            self._tree.delete(item)
        for task in reversed(recent[-8:]):
            self._tree.insert("", tk.END, values=(
                task.get("name", ""),
                task.get("type", "下载"),
                task.get("status", ""),
                task.get("time", "")
            ))

    def _build(self):
        cv = tk.Canvas(self.frame, bg=self.C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(self.frame, orient="vertical", command=cv.yview)
        sf = tk.Frame(cv, bg=self.C["bg"])
        sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0), window=sf, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfigure(
            cv.find_all()[0], width=e.width) if cv.find_all() else None)
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=0, pady=0)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-1*(e.delta/120)),"units"))

        C = self.C
        PAD = 24

        # 欢迎
        tk.Label(sf, text="👋 欢迎回来", font=("微软雅黑", 18, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=PAD, pady=(PAD,4))
        tk.Label(sf, text="稀饭视频工具箱 Pro · 一站式视频处理平台",
                 font=("微软雅黑", 11), bg=C["bg"], fg=C["text2"]).pack(anchor="w", padx=PAD, pady=(0,16))

        # 统计卡片行
        cards = tk.Frame(sf, bg=C["bg"])
        cards.pack(fill=tk.X, padx=PAD, pady=(0,16))
        cards.grid_columnconfigure((0,1,2,3), weight=1)

        from main import StatCard
        self.card_dl = StatCard(cards, C, "📥", "今日下载", "0", C["primary"])
        self.card_dl.grid(row=0, column=0, sticky="ew", padx=(0,8), pady=4)
        self.card_speed = StatCard(cards, C, "⚡", "当前速度", "0 MB/s", C["success"])
        self.card_speed.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        self.card_gpu = StatCard(cards, C, "🎮", "GPU状态", "RTX 3070", C["gradient_e"])
        self.card_gpu.grid(row=0, column=2, sticky="ew", padx=4, pady=4)
        self.card_total = StatCard(cards, C, "📊", "总处理量", "0 个", C["warning"])
        self.card_total.grid(row=0, column=3, sticky="ew", padx=(8,0), pady=4)

        # 最近任务 + 快速入口 两栏
        row2 = tk.Frame(sf, bg=C["bg"])
        row2.pack(fill=tk.BOTH, expand=True, padx=PAD, pady=(0,16))
        row2.grid_columnconfigure(0, weight=3)
        row2.grid_columnconfigure(1, weight=2)

        # 左: 最近任务
        card1 = tk.Frame(row2, bg=C["card"], padx=18, pady=16)
        card1.grid(row=0, column=0, sticky="nsew", padx=(0,8), pady=4)
        tk.Label(card1, text="📋 最近任务", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,10))

        cols = ("任务", "类型", "状态", "时间")
        tree = ttk.Treeview(card1, columns=cols, show="headings", height=8)
        style = ttk.Style()
        style.configure("Dash.Treeview", rowheight=34, font=("微软雅黑", 10))
        tree.configure(style="Dash.Treeview")
        for c, w in zip(cols, [250,80,80,120]):
            tree.heading(c, text=c); tree.column(c, width=w, anchor="center" if c!="任务" else "w")
        tree.pack(fill=tk.BOTH, expand=True)
        # 示例数据
        for name, typ, status, t in [
            ("进击的巨人 最终季", "下载", "✅ 完成", "今天 10:30"),
            ("鬼灭之刃 柱训练篇", "下载", "⬇ 进行中", "今天 10:15"),
            ("视频处理_合集01", "处理", "✅ 完成", "昨天 22:00"),
        ]:
            tree.insert("", tk.END, values=(name, typ, status, t))

        # 右: 快速入口
        card2 = tk.Frame(row2, bg=C["card"], padx=18, pady=16)
        card2.grid(row=0, column=1, sticky="nsew", padx=(8,0), pady=4)
        tk.Label(card2, text="🚀 快速入口", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,12))

        from main import GlowButton
        btns = [
            ("📥 视频下载", "download", "primary"),
            ("🎬 视频处理", "video_proc", "primary"),
            ("🖼️ 视频套框", "video_frame", "primary"),
            ("✂️ 视频分割", "video_split", "secondary"),
            ("🔗 视频合并", "video_merge", "secondary"),
            ("🤖 AI字幕", "ai_sub", "secondary"),
        ]
        grid_f = tk.Frame(card2, bg=C["card"])
        grid_f.pack(fill=tk.BOTH, expand=True)
        for i, (text, pid, style) in enumerate(btns):
            GlowButton(grid_f, text=text, style=style, width=150, height=38,
                       command=lambda p=pid: self._goto(p)).grid(row=i//2, column=i%2, padx=4, pady=4, sticky="ew")
        grid_f.grid_columnconfigure((0,1), weight=1)

        # 系统信息
        card3 = tk.Frame(sf, bg=C["card"], padx=18, pady=16)
        card3.pack(fill=tk.X, padx=PAD, pady=(0,20))
        tk.Label(card3, text="💻 系统信息", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        info_grid = tk.Frame(card3, bg=C["card"])
        info_grid.pack(fill=tk.X)
        info = [
            ("GPU", "NVIDIA RTX 3070 · NVENC H265 ✓"),
            ("Python", "3.12.13 · Anaconda 26.1.1"),
            ("FFmpeg", "v7.1.1 · 支持硬件加速"),
            ("存储", r"G:\测试下载 · 已用 2.8TB"),
        ]
        for i, (k, v) in enumerate(info):
            tk.Label(info_grid, text=k, font=("微软雅黑", 10, "bold"),
                     bg=C["card"], fg=C["text2"], width=8, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            tk.Label(info_grid, text=v, font=("微软雅黑", 10),
                     bg=C["card"], fg=C["text"]).grid(row=i, column=1, sticky="w", padx=10, pady=2)

        self._tree = tree

    def _goto(self, pid):
        root = self.frame.winfo_toplevel()
        if hasattr(root, '_app_ref'):
            root._app_ref.switch_page(pid)

    def _animate(self):
        pass
