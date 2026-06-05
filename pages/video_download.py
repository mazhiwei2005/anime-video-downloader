#!/usr/bin/env python3
"""视频下载页面 v4 - 右键菜单 + 多进度条 + 重复链接 + 重试修复"""
import os, re, json, time, math, tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading, queue
import requests, urllib3
import base64, subprocess
urllib3.disable_warnings()

# 从配置文件读取域名，如果没有则使用默认值
_config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
_config = {}
try:
    if os.path.exists(_config_path):
        with open(_config_path, 'r', encoding='utf-8') as f:
            _config = json.load(f)
except: pass

SITE = _config.get("active_domain", "https://anime.xifanacg.com")
ANICH_API = "https://anich.sends.eu.org"
CHUNK_SIZE = 1048576

class DownloadPage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self.session = None
        self._downloading = False
        self._cancel = False
        self._paused = False
        self.download_queue = queue.Queue()
        self.added_anime = set()
        self.item_urls = {}  # {item_iid: url} 存储每个tree项对应的原始链接
        self.stats = {"ok":0, "fail":0, "eps":0, "bytes":0}
        self._dl_log = []
        self._per_task_progress = {}  # {anime_name: pct}
        self._active_workers = 0
        self._build()
        self._init_session()

    def show(self): pass
    def hide(self): pass

    def _setup_drop_target(self):
        """设置链接输入框的拖拽支持"""
        try:
            self.link_text.drop_target_register('DND_Text')
            self.link_text.dnd_bind('<<Drop>>', self._on_drop)
        except Exception:
            # tkinterdnd2不可用时，用备选方案
            self._setup_drop_fallback()

    def _setup_drop_fallback(self):
        """无tkinterdnd2时的备选：点击输入框时自动粘贴剪贴板"""
        # 绑定鼠标进入时检查剪贴板（弱提示）
        self.link_text.bind('<FocusIn>', self._on_focus_paste)

    def _on_focus_paste(self, event=None):
        """焦点进入时提示用户Ctrl+V粘贴"""
        pass  # 不自动粘贴，只做标记

    def _on_drop(self, event):
        """处理拖拽进入的内容"""
        try:
            data = event.data.strip()
            # 处理可能的花括号包裹（Windows路径带空格）
            if data.startswith('{') and data.endswith('}'):
                data = data[1:-1]
            # 提取URL
            urls = re.findall(r'https?://[^\s<>"\']+', data)
            if urls:
                # 如果输入框有默认示例链接，先清空
                current = self.link_text.get("1.0", tk.END).strip()
                if current and not current.startswith("http"):
                    self.link_text.delete("1.0", tk.END)
                for url in urls:
                    # 检查是否已有内容，有则换行追加
                    existing = self.link_text.get("1.0", tk.END).strip()
                    if existing:
                        self.link_text.insert(tk.END, "\n")
                    self.link_text.insert(tk.END, url)
                self._set_status(f"📥 已拖入 {len(urls)} 个链接")
                self._log(f"📥 拖拽导入: {len(urls)} 个链接")
            else:
                # 不是URL，可能是纯文本/文件路径
                lines = data.split('\n')
                current = self.link_text.get("1.0", tk.END).strip()
                if current and not current.startswith("http"):
                    self.link_text.delete("1.0", tk.END)
                for line in lines:
                    line = line.strip()
                    if line:
                        existing = self.link_text.get("1.0", tk.END).strip()
                        if existing:
                            self.link_text.insert(tk.END, "\n")
                        self.link_text.insert(tk.END, line)
                self._set_status(f"📥 已拖入内容")
        except Exception as e:
            self._log(f"⚠ 拖拽处理出错: {e}")

    def _build(self):
        C = self.C
        PAD = 24
        from main import GlowProgress

        # ═══ 输入卡片（顶部固定）═══
        card = tk.Frame(self.frame, bg=C["card"], padx=20, pady=10)
        card.pack(fill=tk.X, padx=PAD, pady=(8,4))
        tk.Label(card, text="🔗 输入动漫链接", font=("微软雅黑", 13, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w")
        tk.Label(card, text="每行一个 · 支持批量粘贴 · 支持Markdown链接 · 支持从文件导入 · 支持拖拽链接到此处 · 允许重复链接（自动重试失败集数）",
                 font=("微软雅黑", 9), bg=C["card"], fg=C["text3"]).pack(anchor="w", pady=(0,4))

        # 域名快速切换
        domain_row = tk.Frame(card, bg=C["card"])
        domain_row.pack(fill=tk.X, pady=(0,6))
        tk.Label(domain_row, text="🌐 当前站点:", font=("微软雅黑", 10),
                 bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)

        # 加载域名列表
        self._domains = [{"name": "默认", "url": SITE}]
        try:
            if os.path.exists(_config_path):
                with open(_config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                self._domains = cfg.get("anime_domains", self._domains)
        except: pass

        self.domain_var = tk.StringVar(value=SITE)
        domain_names = [f"{d['name']} ({d['url']})" for d in self._domains]
        self.domain_combo = ttk.Combobox(domain_row, textvariable=self.domain_var,
                                          values=[d['url'] for d in self._domains],
                                          state="readonly", width=40)
        self.domain_combo.pack(side=tk.LEFT, padx=8)
        # 设置当前选中
        for i, d in enumerate(self._domains):
            if d['url'] == SITE:
                self.domain_combo.current(i)
                break

        tk.Button(domain_row, text="🔄 刷新列表", command=self._refresh_domains,
                  font=("微软雅黑", 9), bg="#E5E7EB", fg=C["text"],
                  activebackground="#D1D5DB", relief="flat", padx=8, pady=2,
                  cursor="hand2").pack(side=tk.LEFT, padx=4)

        row = tk.Frame(card, bg=C["card"])
        row.pack(fill=tk.X)
        self.link_text = tk.Text(row, height=3, font=("Consolas", 11), bg="#F6F8FA",
                                 fg=C["text"], relief="flat", insertbackground=C["primary"],
                                 highlightthickness=2, highlightcolor=C["primary"],
                                 highlightbackground=C["border"])
        self.link_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.link_text.insert("1.0", f"{SITE}/bangumi/3235.html")
        # 拖拽支持：从浏览器/文件管理器拖入链接
        self._setup_drop_target()

        bf = tk.Frame(row, bg=C["card"])
        bf.pack(side=tk.RIGHT, padx=(12,0))
        tk.Button(bf, text="🚀 开始解析", command=self._parse,
                  font=("微软雅黑", 11, "bold"), bg=C["primary"], fg="white",
                  activebackground=C["primary_dark"], activeforeground="white",
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(pady=(0,4), fill=tk.X)
        tk.Button(bf, text="📋 粘贴", command=self._paste,
                  font=("微软雅黑", 10), bg="#E5E7EB", fg=C["text"],
                  activebackground="#D1D5DB", relief="flat", padx=12, pady=5,
                  cursor="hand2").pack(pady=(0,4), fill=tk.X)
        tk.Button(bf, text="📂 导入文件", command=self._import_file,
                  font=("微软雅黑", 10), bg="#E5E7EB", fg=C["text"],
                  activebackground="#D1D5DB", relief="flat", padx=12, pady=5,
                  cursor="hand2").pack(pady=(0,4), fill=tk.X)
        tk.Button(bf, text="🗑 清空", command=self._clear,
                  font=("微软雅黑", 10), bg="#E5E7EB", fg=C["text"],
                  activebackground="#D1D5DB", relief="flat", padx=12, pady=5,
                  cursor="hand2").pack(fill=tk.X)

        # ═══ 下载列表（固定高度，不放Canvas里）═══
        card = tk.Frame(self.frame, bg=C["card"], padx=20, pady=12)
        card.pack(fill=tk.X, padx=PAD, pady=(0,8))

        hdr = tk.Frame(card, bg=C["card"])
        hdr.pack(fill=tk.X, pady=(0,8))
        tk.Label(hdr, text="📋 下载列表", font=("微软雅黑", 13, "bold"),
                 bg=C["card"], fg=C["text"]).pack(side=tk.LEFT)
        tk.Button(hdr, text="🗑 删除选中", command=self._delete_selected,
                  font=("微软雅黑", 9), bg=C["danger"], fg="white",
                  activebackground="#DC2626", relief="flat", padx=8, pady=3,
                  cursor="hand2").pack(side=tk.RIGHT, padx=(4,0))
        tk.Button(hdr, text="🔄 重试失败", command=self._retry_failed,
                  font=("微软雅黑", 9), bg=C["warning"], fg="white",
                  activebackground="#D97706", relief="flat", padx=8, pady=3,
                  cursor="hand2").pack(side=tk.RIGHT, padx=(4,0))

        style = ttk.Style()
        style.configure("DL.Treeview", rowheight=32, font=("微软雅黑", 10),
                        background="white", fieldbackground="white", foreground="black")
        style.configure("DL.Treeview.Heading", font=("微软雅黑", 10, "bold"))

        cols = ("名称","集数","状态","进度","速度","ETA")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=5, style="DL.Treeview")
        for c,w in zip(cols,[320,60,100,100,100,80]):
            self.tree.heading(c,text=c)
            self.tree.column(c,width=w,anchor="center" if c!="名称" else "w")
        sb_tree = ttk.Scrollbar(card, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb_tree.set)
        sb_tree.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 右键菜单
        self.ctx_menu = tk.Menu(self.tree, tearoff=0)
        self.ctx_menu.add_command(label="📂 打开文件夹", command=self._ctx_open_folder)
        self.ctx_menu.add_command(label="🔄 重新下载", command=self._ctx_redownload)
        self.ctx_menu.add_command(label="✏️ 编辑", command=self._ctx_edit)
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="📋 复制名称", command=self._ctx_copy_name)
        self.tree.bind("<Button-3>", self._on_right_click)

        # ═══ 多任务进度条区域 ═══
        prog_card = tk.Frame(self.frame, bg=C["card"], padx=20, pady=6)
        prog_card.pack(fill=tk.X, padx=PAD, pady=(0,4))
        tk.Label(prog_card, text="📊 下载进度", font=("微软雅黑", 10, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,4))
        self._prog_frame = tk.Frame(prog_card, bg=C["card"])
        self._prog_frame.pack(fill=tk.X)
        self._prog_bars = {}  # {name: {"frame":Frame, "bar":Canvas, "label":Label}}

        # ═══ 控制面板（用Canvas滚动）═══
        cv = tk.Canvas(self.frame, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(self.frame, orient="vertical", command=cv.yview)
        sf = tk.Frame(cv, bg=C["bg"])
        sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0), window=sf, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfigure(
            cv.find_all()[0], width=e.width) if cv.find_all() else None)
        # ═══ 固定底部状态栏（不随Canvas滚动）═══
        status_bar = tk.Frame(self.frame, bg=C["card"], padx=20, pady=8)
        status_bar.pack(fill=tk.X, padx=PAD, pady=(0,8), side=tk.BOTTOM)

        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-1*(e.delta/120)),"units"))

        self.progress = GlowProgress(status_bar, width=700, height=14)
        self.progress.pack(fill=tk.X, pady=(0,6))

        sr = tk.Frame(status_bar, bg=C["card"])
        sr.pack(fill=tk.X)

        self.lbl_speed = tk.Label(sr, text="⬇ 0 MB/s", font=("Consolas", 12, "bold"),
                                  bg=C["card"], fg=C["primary"])
        self.lbl_speed.pack(side=tk.LEFT, padx=(0,16))
        self.lbl_stats = tk.Label(sr, text="0 成功 · 0 失败", font=("微软雅黑", 10),
                                  bg=C["card"], fg=C["text2"])
        self.lbl_stats.pack(side=tk.LEFT, padx=(0,16))
        self.lbl_status = tk.Label(sr, text="就绪", font=("微软雅黑", 10),
                                   bg=C["primary_light"], fg=C["primary"], padx=10, pady=4)
        self.lbl_status.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # ─── 输出 + 控制 ───
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(8,8))

        r = tk.Frame(card, bg=C["card"])
        r.pack(fill=tk.X, pady=(0,8))
        tk.Label(r, text="💾 保存目录", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.out_dir = tk.StringVar(value=r"G:\测试下载")
        tk.Entry(r, textvariable=self.out_dir, font=("微软雅黑", 10), bg="#F6F8FA",
                 relief="flat", highlightthickness=1, highlightcolor=C["primary"],
                 highlightbackground=C["border"]).pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        tk.Button(r, text="浏览", command=self._choose_dir,
                  font=("微软雅黑", 10), bg="#E5E7EB", fg=C["text"],
                  activebackground="#D1D5DB", relief="flat", padx=10, pady=4,
                  cursor="hand2").pack(side=tk.LEFT)

        r2 = tk.Frame(card, bg=C["card"])
        r2.pack(fill=tk.X, pady=(0,8))
        tk.Label(r2, text="并发下载", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.concurrent = tk.IntVar(value=2)
        tk.Spinbox(r2, from_=1, to=5, textvariable=self.concurrent, width=4,
                   font=("微软雅黑", 10), relief="flat", bg="#F6F8FA").pack(side=tk.LEFT, padx=8)
        tk.Label(r2, text="个任务同时下载", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        tk.Label(r2, text="  失败重试", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.retry_count = tk.IntVar(value=3)
        tk.Spinbox(r2, from_=0, to=10, textvariable=self.retry_count, width=4,
                   font=("微软雅黑", 10), relief="flat", bg="#F6F8FA").pack(side=tk.LEFT, padx=8)
        tk.Label(r2, text="次", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)

        r3 = tk.Frame(card, bg=C["card"])
        r3.pack(fill=tk.X, pady=(0,8))
        tk.Button(r3, text="▶ 全部开始", command=self._start,
                  font=("微软雅黑", 11, "bold"), bg=C["success"], fg="white",
                  activebackground="#059669", activeforeground="white",
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=(0,8))
        tk.Button(r3, text="⏸ 暂停", command=self._toggle_pause,
                  font=("微软雅黑", 11), bg=C["warning"], fg="white",
                  activebackground="#D97706", relief="flat", padx=12, pady=8,
                  cursor="hand2").pack(side=tk.LEFT, padx=(0,8))
        tk.Button(r3, text="⏹ 停止", command=self._stop,
                  font=("微软雅黑", 11, "bold"), bg=C["danger"], fg="white",
                  activebackground="#DC2626", activeforeground="white",
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(side=tk.LEFT, padx=(0,20))

        # ─── 下载日志（在Canvas内）───
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(0,20))
        tk.Label(card, text="📜 下载日志", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,6))
        self.log_text = tk.Text(card, height=5, font=("Consolas", 9), bg="#F6F8FA",
                                fg=C["text"], relief="flat", wrap=tk.WORD)
        self.log_text.pack(fill=tk.X)

    # ═══════════════════════════════════════
    #  右键菜单
    # ═══════════════════════════════════════
    def _on_right_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.ctx_menu.post(event.x_root, event.y_root)

    def _ctx_open_folder(self):
        """打开选中动漫的下载文件夹"""
        sel = self.tree.selection()
        if not sel: return
        name = self.tree.item(sel[0], "values")[0]
        safe = re.sub(r'[<>:"/\\|?*]','', name)[:80]
        folder = os.path.join(self.out_dir.get(), safe)
        if os.path.exists(folder):
            os.startfile(folder)
            self._set_status(f"📂 已打开: {folder}")
        else:
            messagebox.showinfo("提示", f"文件夹不存在:\n{folder}")

    def _ctx_redownload(self):
        """重新下载选中项（重新解析并加入下载队列）"""
        sel = self.tree.selection()
        if not sel: return
        count = 0
        for item in sel:
            vals = self.tree.item(item, "values")
            name = vals[0]
            url = self.item_urls.get(item)
            if not url:
                self._log(f"⚠ {name} 没有保存原始链接")
                continue
            self.tree.set(item, "状态", "🔄 重排队中")
            self.tree.set(item, "进度", "—")
            self.tree.set(item, "速度", "—")
            self.tree.set(item, "ETA", "—")
            vid_m = re.search(r'/(\d+)(?:/|\.html)', url)
            if vid_m:
                self.added_anime.discard(vid_m.group(1))
            count += 1
        if count > 0:
            self._set_status(f"🔄 {count} 个任务正在重新解析...")
            threading.Thread(target=self._do_retry,
                             args=[(item, self.tree.item(item, "values")[0], self.item_urls.get(item, ""))
                                   for item in sel if self.item_urls.get(item)],
                             daemon=True).start()

    def _ctx_edit(self):
        """编辑选中项的名称和链接"""
        sel = self.tree.selection()
        if not sel: return
        item = sel[0]
        vals = self.tree.item(item, "values")
        old_name = vals[0]
        old_url = self.item_urls.get(item, "")

        dlg = tk.Toplevel(self.frame)
        dlg.title("编辑任务")
        dlg.geometry("500x180")
        dlg.resizable(False, False)
        dlg.transient(self.frame.winfo_toplevel())
        dlg.grab_set()

        tk.Label(dlg, text="动漫名称:", font=("微软雅黑", 10)).pack(pady=(12,2))
        name_var = tk.StringVar(value=old_name)
        ent_name = tk.Entry(dlg, textvariable=name_var, font=("微软雅黑", 11), width=50)
        ent_name.pack(pady=2)

        tk.Label(dlg, text="动漫链接:", font=("微软雅黑", 10)).pack(pady=(8,2))
        url_var = tk.StringVar(value=old_url)
        ent_url = tk.Entry(dlg, textvariable=url_var, font=("微软雅黑", 10), width=50)
        ent_url.pack(pady=2)

        def confirm():
            new_name = name_var.get().strip()
            new_url = url_var.get().strip()
            if new_name:
                self.tree.set(item, "名称", new_name)
            if new_url and new_url != old_url:
                self.item_urls[item] = new_url
                self._log(f"✏️ 链接已更新: {new_name}")
                # 如果链接变了，从added_anime中移除旧的，允许重新解析
                vid_m = re.search(r'/(\d+)(?:/|\.html)', old_url)
                if vid_m:
                    self.added_anime.discard(vid_m.group(1))
                self._log(f"✏️ 改链接后需重新解析下载")
            if new_name != old_name:
                self._log(f"✏️ 重命名: {old_name} → {new_name}")
            dlg.destroy()

        tk.Button(dlg, text="确认", command=confirm, font=("微软雅黑", 10),
                  bg=self.C["primary"], fg="white", relief="flat", padx=20, pady=4).pack(pady=10)
        ent_name.bind("<Return>", lambda e: confirm())
        ent_url.bind("<Return>", lambda e: confirm())

    def _ctx_copy_name(self):
        """复制选中项名称"""
        sel = self.tree.selection()
        if not sel: return
        name = self.tree.item(sel[0], "values")[0]
        self.frame.clipboard_clear()
        self.frame.clipboard_append(name)
        self._set_status(f"📋 已复制: {name}")

    def _insert_tree_item(self, name, ep_count, url):
        """主线程中插入tree项并记录URL"""
        iid = self.tree.insert("", tk.END, values=(name, ep_count, "⏳ 待下载", "—", "—", "—"))
        self.item_urls[iid] = url

    # ═══════════════════════════════════════
    #  多任务进度条管理
    # ═══════════════════════════════════════
    def _add_prog_bar(self, name):
        """为一个任务添加进度条"""
        if name in self._prog_bars:
            return
        C = self.C
        f = tk.Frame(self._prog_frame, bg=C["card"])
        f.pack(fill=tk.X, pady=1)
        lbl = tk.Label(f, text=name[:20], font=("微软雅黑", 9), bg=C["card"],
                       fg=C["text2"], width=22, anchor="w")
        lbl.pack(side=tk.LEFT)
        bar_bg = tk.Frame(f, bg="#E5E7EB", height=12, width=300)
        bar_bg.pack(side=tk.LEFT, padx=6, fill=tk.X, expand=True)
        bar_bg.pack_propagate(False)
        bar_fill = tk.Frame(bar_bg, bg=C["primary"], height=12)
        bar_fill.place(x=0, y=0, relheight=1.0, width=0)
        pct_lbl = tk.Label(f, text="0%", font=("Consolas", 9), bg=C["card"],
                           fg=C["text"], width=5)
        pct_lbl.pack(side=tk.LEFT, padx=4)
        self._prog_bars[name] = {"frame": f, "bar_bg": bar_bg, "bar_fill": bar_fill,
                                 "pct_lbl": pct_lbl, "pct": 0}

    def _update_prog_bar(self, name, pct):
        """更新某任务的进度条"""
        if name not in self._prog_bars:
            self._add_prog_bar(name)
        info = self._prog_bars[name]
        info["pct"] = pct
        bar_w = info["bar_bg"].winfo_width()
        fill_w = max(0, int(bar_w * pct / 100))
        info["bar_fill"].place(x=0, y=0, relheight=1.0, width=fill_w)
        info["pct_lbl"].config(text=f"{pct}%")
        if pct >= 100:
            info["bar_fill"].config(bg=self.C["success"])

    def _remove_prog_bar(self, name):
        """下载完成后移除进度条"""
        if name in self._prog_bars:
            self._prog_bars[name]["frame"].destroy()
            del self._prog_bars[name]

    # ═══════════════════════════════════════
    #  Session & 工具方法
    # ═══════════════════════════════════════
    def _init_session(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "*/*",
        })
        try:
            # 使用当前选中的域名初始化会话
            active_site = self._get_active_domain() if hasattr(self, 'domain_var') else SITE
            self.session.get(active_site, verify=False, timeout=10)
        except: pass

    def _is_anich_url(self, url):
        """判断是否为AniCh链接"""
        return "anich" in url.lower() or "emmmm.eu.org" in url.lower()

    def _parse_anich_page(self, url):
        """解析AniCh页面，获取bangumi ID和集数列表"""
        m = re.search(r'/b/(\d+)', url)
        if not m:
            return None
        bangumi_id = m.group(1)

        resp = self.session.get(url, verify=False, timeout=30)
        resp.encoding = "utf-8"

        data_match = re.search(r'window\.\$data\s*=\s*(\{.*?\})\s*</script>', resp.text, re.DOTALL)
        if not data_match:
            return None

        try:
            data = json.loads(data_match.group(1))
            bangumi_key = f"bangumi-{bangumi_id}"
            if bangumi_key not in data:
                return None

            bangumi_data = data[bangumi_key]
            title = bangumi_data.get('data', {}).get('title', f'AniCh_{bangumi_id}')
            episodes = bangumi_data.get('episodes', [])

            eps = []
            for ep in episodes:
                if ep.get('status', False):
                    eps.append({
                        'sort': ep['sort'],
                        'title': ep.get('title', ''),
                    })

            return {
                'id': bangumi_id,
                'name': title,
                'eps': eps,
                'total': len(episodes),
                'site': 'anich',
            }
        except:
            return None

    def _get_anich_m3u8(self, bangumi_id, episode):
        """获取AniCh视频URL（优先MP4直链，其次m3u8）"""
        try:
            resp = self.session.get(f"{ANICH_API}/vod/{bangumi_id}/{episode}", verify=False, timeout=30)
            if resp.status_code != 200:
                return None

            data = json.loads(resp.text)
            raw = bytes(data)

            mp4_urls = []
            m3u8_urls = []
            all_b64 = re.findall(rb'[A-Za-z0-9+/]{20,}={0,2}', raw)

            for b64 in all_b64:
                b64_str = b64.decode('ascii')
                for skip in range(0, 5):
                    candidate = b64_str[skip:]
                    padded = candidate + '=' * (4 - len(candidate) % 4) if len(candidate) % 4 else candidate
                    try:
                        decoded = base64.b64decode(padded).decode('utf-8', errors='ignore')
                        fixed = re.sub(r'[^\x00-\x7f]*\d*ps://', 'https://', decoded)
                        for url_match in re.finditer(r'https?://[a-zA-Z0-9._:/-]+(?:\.mp4|\.m3u8)[^\s"\'<>]*', fixed):
                            url = url_match.group(0)
                            if '.mp4' in url and '.m3u8' not in url:
                                mp4_urls.append(url)
                            elif '.m3u8' in url:
                                m3u8_urls.append(url)
                    except:
                        pass

            if mp4_urls:
                return mp4_urls[0]
            if m3u8_urls:
                return m3u8_urls[0]
            return None
        except:
            return None
    
    def _choose_dir(self):
        p = filedialog.askdirectory()
        if p: self.out_dir.set(p)

    def _clear(self): self.link_text.delete("1.0", tk.END)

    def _refresh_domains(self):
        """刷新域名列表"""
        try:
            if os.path.exists(_config_path):
                with open(_config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                self._domains = cfg.get("anime_domains", self._domains)
                self.domain_combo['values'] = [d['url'] for d in self._domains]
                self._set_status("🔄 域名列表已刷新")
        except Exception as e:
            messagebox.showerror("错误", f"刷新域名列表失败: {e}")

    def _get_active_domain(self):
        """获取当前选中的域名"""
        return self.domain_var.get()

    def _auto_detect_domains(self, links):
        """自动检测链接中的域名，如果不在配置中则添加"""
        try:
            # 提取所有链接中的域名
            new_domains = set()
            for link in links:
                # 提取URL
                url_match = re.search(r'https?://[^\s\)]+', link)
                if not url_match:
                    continue
                url = url_match.group()

                # 提取域名部分
                domain_match = re.search(r'https?://([^/]+)', url)
                if domain_match:
                    domain = domain_match.group(1)
                    new_domains.add(domain)

            if not new_domains:
                return

            # 读取当前配置
            if not os.path.exists(_config_path):
                return

            with open(_config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            existing_domains = config.get("anime_domains", [])
            existing_urls = {d["url"] for d in existing_domains}

            # 检查哪些是新域名
            added = []
            for domain in new_domains:
                # 构造完整URL
                full_url = f"https://{domain}"

                # 检查是否已存在（检查域名部分）
                domain_exists = False
                for d in existing_domains:
                    existing_domain = re.search(r'https?://([^/]+)', d.get("url", ""))
                    if existing_domain and existing_domain.group(1) == domain:
                        domain_exists = True
                        break

                if not domain_exists:
                    # 自动生成名称（使用域名的主要部分）
                    name = domain.split('.')[0].capitalize()
                    if len(domain.split('.')) > 2:
                        # 如 bimiacg14.net -> Bimiacg14
                        name = domain.split('.')[0].capitalize()

                    existing_domains.append({
                        "name": name,
                        "url": full_url,
                        "enabled": True
                    })
                    added.append(f"{name} ({full_url})")

            # 如果有新域名，保存配置并更新UI
            if added:
                config["anime_domains"] = existing_domains
                with open(_config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)

                # 更新本地域名列表
                self._domains = existing_domains
                self.root.after(0, lambda: self.domain_combo.configure(
                    values=[d['url'] for d in self._domains]))

                # 提示用户
                msg = "🌐 自动添加了新域名:\n" + "\n".join(added)
                self.root.after(0, lambda: messagebox.showinfo("新域名检测", msg))
                self._log(f"🌐 自动添加域名: {', '.join(added)}")

        except Exception as e:
            print(f"[自动域名检测] 错误: {e}")

    def _paste(self):
        try: self.link_text.insert(tk.END, self.frame.clipboard_get()+"\n")
        except: pass

    def _import_file(self):
        p = filedialog.askopenfilename(filetypes=[("文本文件","*.txt"),("所有","*.*")])
        if not p: return
        try:
            with open(p, 'r', encoding='utf-8') as f:
                content = f.read()

            # 从配置获取所有域名，构建正则表达式
            domains_pattern = r'xifanacg\.com|bimiacg\d*\.net'
            try:
                if os.path.exists(_config_path):
                    with open(_config_path, 'r', encoding='utf-8') as f:
                        cfg = json.load(f)
                    domains = cfg.get("anime_domains", [])
                    if domains:
                        # 提取域名部分并转义
                        domain_parts = []
                        for d in domains:
                            url = d.get("url", "")
                            # 从URL提取域名部分
                            match = re.search(r'https?://([^/]+)', url)
                            if match:
                                domain_parts.append(re.escape(match.group(1)))
                        if domain_parts:
                            domains_pattern = "|".join(domain_parts)
            except: pass

            urls = re.findall(rf'https?://(?:{domains_pattern})/(?:watch|bangumi)/\d+(?:/\d+/\d+)?\.html', content)
            if urls:
                self.link_text.insert(tk.END, '\n'.join(urls) + '\n')
                self._set_status(f"📂 从文件导入 {len(urls)} 个链接")
            else:
                messagebox.showinfo("提示", "文件中未找到动漫链接")
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败: {e}")

    def _delete_selected(self):
        sel = self.tree.selection()
        if not sel: return
        for item in sel:
            name = self.tree.item(item, "values")[0]
            self._remove_prog_bar(name)
            self.item_urls.pop(item, None)
            self.tree.delete(item)
        self._set_status(f"🗑 已删除 {len(sel)} 个任务")

    def _retry_failed(self):
        """真正重试失败的任务：重新解析链接并加入下载队列"""
        failed_items = []
        for item in self.tree.get_children():
            vals = self.tree.item(item, "values")
            status = str(vals[2])
            if "失败" in status or "⚠" in status or "重试" in status:
                url = self.item_urls.get(item)
                if url:
                    failed_items.append((item, vals[0], url))
                else:
                    self._log(f"⚠ {vals[0]} 没有保存原始链接，无法重试")

        if not failed_items:
            self._set_status("没有可重试的失败任务（需要原始链接）")
            return

        self._set_status(f"🔄 正在重试 {len(failed_items)} 个失败任务...")
        for item, name, url in failed_items:
            self.tree.set(item, "状态", "🔄 重试中")
            self.tree.set(item, "进度", "—")
            self.tree.set(item, "速度", "—")
            self.tree.set(item, "ETA", "—")
            # 从added_anime移除允许重新解析
            vid_m = re.search(r'/(\d+)(?:/|\.html)', url)
            if vid_m:
                self.added_anime.discard(vid_m.group(1))

        # 后台线程重新解析
        threading.Thread(target=self._do_retry, args=(failed_items,), daemon=True).start()

    def _do_retry(self, failed_items):
        """后台重新解析失败的链接并加入下载队列"""
        for item, name, url in failed_items:
            if self._cancel: break
            try:
                self._log(f"🔄 重试解析: {name}")
                m = re.search(r'/watch/(\d+)/', url) or re.search(r'/bangumi/(\d+)', url)
                if not m:
                    self.frame.after(0, lambda i=item: self.tree.set(i, "状态", "❌ 链接格式错"))
                    continue
                vid = m.group(1)
                active_site = self._get_active_domain() if hasattr(self, 'domain_var') else SITE
                r = self.session.get(f"{active_site}/bangumi/{vid}.html", verify=False, timeout=30)
                r.encoding = "utf-8"
                tm = re.search(r'<title>(.*?)</title>', r.text)
                if not tm:
                    self.frame.after(0, lambda i=item: self.tree.set(i, "状态", "❌ 解析失败"))
                    continue
                new_name = re.split(r'_\w+', tm.group(1).strip())[0].strip()
                new_name = re.split(r'\s*[-|]\s*稀饭动漫', new_name)[0].strip()
                eps = re.findall(r'/watch/(\d+)/(\d+)/(\d+)\.html', r.text)
                fl = [(v,s,n) for v,s,n in eps if s=="1"]
                if not fl:
                    ms = min(int(s) for _,s,_ in eps)
                    fl = [(v,s,n) for v,s,n in eps if int(s)==ms]
                fl = sorted(set(fl), key=lambda x: int(x[2]))
                self.download_queue.put({"id": vid, "name": new_name, "eps": fl, "url": url})
                self.added_anime.add(vid)
                # 更新tree显示
                self.frame.after(0, lambda i=item, n=new_name, t=len(fl): (
                    self.tree.set(i, "名称", n),
                    self.tree.set(i, "集数", t),
                    self.tree.set(i, "状态", "🔄 已重排队")
                ))
                self._log(f"✅ 重试解析成功: {new_name} ({len(fl)}集)")
            except Exception as e:
                self.frame.after(0, lambda i=item: self.tree.set(i, "状态", f"❌ 重试失败"))
                self._log(f"❌ 重试异常: {name} - {e}")
            time.sleep(0.5)
        self._set_status(f"🔄 重试完成，点击▶全部开始下载")

    def _toggle_pause(self):
        self._paused = not self._paused
        self._set_status("⏸ 已暂停" if self._paused else "▶ 继续下载")

    def _log(self, msg):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}\n"
        self._dl_log.append(line)
        try:
            self.frame.after(0, lambda: (self.log_text.insert(tk.END, line), self.log_text.see(tk.END)))
        except: pass

    def _save_stats(self, name="", status="", speed="", url=""):
        """保存下载统计到共享文件"""
        import json
        stats_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "download_stats.json")
        try:
            stats = {}
            if os.path.exists(stats_file):
                with open(stats_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
            today = time.strftime("%Y-%m-%d")
            if stats.get("today_date") != today:
                stats["today_count"] = 0
                stats["today_date"] = today
            stats["today_count"] = stats.get("today_count", 0) + 1
            stats["total_eps"] = stats.get("total_eps", 0) + self.stats.get("eps", 0)
            if speed:
                stats["last_speed"] = speed
            if name:
                recent = stats.get("recent", [])
                recent.append({"name": name, "type": "下载", "status": status, "time": time.strftime("今天 %H:%M"), "url": url})
                if len(recent) > 50:
                    recent = recent[-50:]
                stats["recent"] = recent
            with open(stats_file, 'w', encoding='utf-8') as f:
                json.dump(stats, f, ensure_ascii=False, indent=2)
        except: pass

    def _format_eta(self, seconds):
        if seconds < 0 or seconds > 86400: return "—"
        if seconds < 60: return f"{int(seconds)}秒"
        if seconds < 3600: return f"{int(seconds//60)}分{int(seconds%60)}秒"
        return f"{int(seconds//3600)}时{int(seconds%3600//60)}分"

    def _format_size(self, b):
        if b < 1024: return f"{b}B"
        if b < 1048576: return f"{b/1024:.1f}KB"
        if b < 1073741824: return f"{b/1048576:.1f}MB"
        return f"{b/1073741824:.2f}GB"

    def _check_file(self, path):
        """用ffprobe检测视频文件完整性，返回 (ok, msg)"""
        try:
            # 快速检测: ffprobe -v error 检查容器和流是否有效
            r = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries",
                 "format=duration:stream=codec_type,width,height",
                 "-of", "json", path],
                capture_output=True, text=True, timeout=30
            )
            if r.returncode != 0:
                stderr = r.stderr.strip()
                # 提取关键错误信息
                if "Invalid data" in stderr:
                    return False, "数据损坏"
                if "moov atom not found" in stderr:
                    return False, "moov缺失(文件不完整)"
                if "end of file" in stderr.lower():
                    return False, "文件截断"
                return False, stderr[:80] if stderr else f"exit={r.returncode}"

            # 解析ffprobe输出，检查是否有有效流
            data = json.loads(r.stdout) if r.stdout.strip() else {}
            streams = data.get("streams", [])
            fmt = data.get("format", {})
            if not streams:
                return False, "无视频流"
            has_video = any(s.get("codec_type") == "video" for s in streams)
            if not has_video:
                return False, "无视频流"
            duration = float(fmt.get("duration", 0))
            if duration < 1:
                return False, f"时长异常({duration:.1f}s)"

            return True, "OK"
        except subprocess.TimeoutExpired:
            return False, "检测超时"
        except Exception as e:
            return False, str(e)[:60]

    # ═══════════════════════════════════════
    #  解析（允许重复链接）
    # ═══════════════════════════════════════
    def _parse(self):
        try:
            links = [l.strip() for l in self.link_text.get("1.0",tk.END).strip().split('\n') if l.strip()]
            if not links:
                messagebox.showwarning("提示","请输入链接"); return
            self._set_status("🔍 开始解析...")
            threading.Thread(target=self._do_parse, args=(links,), daemon=True).start()
        except Exception as e:
            self._set_status(f"❌ 解析失败: {e}")

    def _do_parse(self, links):
        ok = skip = 0

        # 自动检测并添加新域名
        self._auto_detect_domains(links)

        for i, link in enumerate(links):
            self._set_status(f"🔍 解析 [{i+1}/{len(links)}]...")
            try:
                # 提取Markdown格式链接中的URL
                url_match = re.search(r'https?://[^\s\)]+', link)
                if url_match: link = url_match.group()
                m = re.search(r'/watch/(\d+)/', link) or re.search(r'/bangumi/(\d+)', link)
                if not m:
                    # 尝试AniCh链接 /b/{id}/{episode}
                    if self._is_anich_url(link):
                        info = self._parse_anich_page(link)
                        if not info:
                            self._log(f"❌ 解析失败: {link[:60]}"); continue
                        # AniCh解析成功，添加到队列
                        anime_info = {
                            "id": info['id'],
                            "name": info['name'],
                            "eps": info['eps'],
                            "total": info['total'],
                            "link": link,
                            "site": "anich",
                        }
                        self.download_queue.put(anime_info)
                        ep_count = len(info['eps'])
                        total_count = info['total']
                        status = f"有{ep_count}集" if ep_count < total_count else f"{total_count}集"
                        self.root.after(0, lambda n=info['name'], t=status, l=link:
                            self.tree.insert("", tk.END, values=(n, t, "待下载", "0%", l)))
                        self._log(f"✅ {info['name']} - {status}")
                        ok += 1
                    else:
                        self._log(f"❌ 格式错误: {link[:60]} (需要bangumi/watch/AniCh链接)")
                    continue
                vid = m.group(1)

                # 允许重复链接：检查是否已存在，如果存在则检查失败/缺失集数
                if vid in self.added_anime:
                    # 找到已有的tree项，检查是否有失败或缺失
                    existing_item = None
                    for it in self.tree.get_children():
                        vals = self.tree.item(it, "values")
                        # 通过检查是否是同一个vid来找到
                        # 由于tree不存vid，我们通过名称匹配
                        # 这里简化处理：允许重复添加
                        pass
                    # 允许重复，不跳过
                    self._log(f"🔁 重复链接，检查失败集数: {link[:60]}")

                if not self.session: self._set_status("❌ Session未初始化"); return
                active_site = self._get_active_domain() if hasattr(self, 'domain_var') else SITE
                r = self.session.get(f"{active_site}/bangumi/{vid}.html", verify=False, timeout=30)
                r.encoding="utf-8"
                tm = re.search(r'<title>(.*?)</title>', r.text)
                if not tm: self._log(f"❌ 未找到标题: {link[:60]}"); continue
                name = re.split(r'_\w+', tm.group(1).strip())[0].strip()
                name = re.split(r'\s*[-|]\s*稀饭动漫', name)[0].strip()
                eps = re.findall(r'/watch/(\d+)/(\d+)/(\d+)\.html', r.text)
                fl = [(v,s,n) for v,s,n in eps if s=="1"]
                if not fl:
                    ms=min(int(s) for _,s,_ in eps); fl=[(v,s,n) for v,s,n in eps if int(s)==ms]
                fl = sorted(set(fl), key=lambda x:int(x[2]))
                self.download_queue.put({"id":vid,"name":name,"eps":fl,"url":link})
                self.added_anime.add(vid)
                self.frame.after(0, self._insert_tree_item, name, len(fl), link)
                self._log(f"✅ 解析: {name} ({len(fl)}集)")
                ok+=1
            except Exception as e:
                self._log(f"❌ 异常: {e}")
            time.sleep(0.5)
        self._set_status(f"✅ 解析完成 {ok}/{len(links)}，跳过 {skip} 重复")

    # ═══════════════════════════════════════
    #  下载控制
    # ═══════════════════════════════════════
    def _start(self):
        if self._downloading: return
        if self.download_queue.empty(): messagebox.showinfo("提示","队列为空"); return
        self._downloading=True; self._cancel=False; self._paused=False
        self.stats = {"ok":0, "fail":0, "eps":0, "bytes":0}
        self._log("下载开始")
        n = self.concurrent.get()
        for i in range(n):
            threading.Thread(target=self._dl_worker, args=(i,), daemon=True).start()

    def _stop(self):
        self._cancel=True; self._downloading=False; self._paused=False
        self._log("下载已停止")

    def _dl_worker(self, worker_id):
        t0 = time.time()
        out = self.out_dir.get()
        while not self.download_queue.empty() and not self._cancel:
            while self._paused and not self._cancel: time.sleep(0.5)
            if self._cancel: break
            try: anime = self.download_queue.get(timeout=1)
            except: break

            item=None
            for it in self.tree.get_children():
                if self.tree.item(it,"values")[0]==anime["name"]: item=it; break
            if not item: continue

            safe = re.sub(r'[<>:"/\\|?*]','',anime["name"])[:80]
            d = os.path.join(out, safe)

            existing=set()
            if os.path.exists(d):
                for f in os.listdir(d):
                    if f.endswith('.mp4'):
                        for pattern in [r'第(\d+)集', r'EP(\d+)', r'ep(\d+)', r'_0*(\d+)\.', r' 0*(\d+)\.']:
                            em=re.search(pattern, f)
                            if em: existing.add(em.group(1).zfill(2)); break

            site = anime.get("site", "xifan")
            if site == "anich":
                to_dl=[ep for ep in anime["eps"] if str(ep['sort']).zfill(2) not in existing]
            else:
                to_dl=[(v,s,n) for v,s,n in anime["eps"] if n.zfill(2) not in existing]
            if not to_dl:
                self.frame.after(0,lambda i=item: self.tree.set(i,"状态","✅ 已存在"))
                self.stats["ok"]+=1
                self._log(f"已存在: {anime['name']}")
                continue

            self.frame.after(0,lambda i=item,m=len(to_dl): self.tree.set(i,"状态",f"⬇ 补{m}集"))
            self._log(f"下载: {anime['name']} 缺{len(to_dl)}集")
            os.makedirs(d,exist_ok=True)
            ok=len(existing); fail=0

            # 添加进度条
            self.frame.after(0, lambda n=anime["name"]: self._add_prog_bar(n))

            for idx, ep_data in enumerate(to_dl):
                if self._cancel: break
                while self._paused and not self._cancel: time.sleep(0.5)
                if site == "anich":
                    ep_sort = ep_data['sort']
                    ep = str(ep_sort).zfill(2)
                else:
                    v, s, n = ep_data
                    ep = n.zfill(2)
                epf=os.path.join(d,f"第{ep}集.mp4")
                self.frame.after(0,lambda i=item,p=f"{ok+idx+1}/{len(anime['eps'])}": self.tree.set(i,"进度",p))

                max_retry = self.retry_count.get()
                downloaded = False
                for attempt in range(max_retry + 1):
                    if self._cancel: break
                    try:
                        if site == "anich":
                            self._download_anich_ep(anime["id"], ep_sort, epf, item, anime["name"])
                        else:
                            self._download_ep(v, s, n, epf, item, anime["name"])
                        ok+=1; self.stats["eps"]+=1; downloaded=True; break
                    except Exception as e:
                        if attempt < max_retry:
                            ep_name = str(ep_sort) if site == "anich" else n
                            self._log(f"  重试 ep{ep_name} ({attempt+1}/{max_retry})")
                            time.sleep(2 * (attempt + 1))
                if not downloaded and not self._cancel: fail+=1
                time.sleep(0.3)

            total_eps = len(anime['eps'])
            status = "✅ 完成" if fail==0 else (f"⚠️ {ok}/{total_eps}" if ok>len(existing) else "❌ 失败")
            self.stats["ok" if ok>len(existing) else "fail"]+=1
            self.frame.after(0,lambda i=item,s=status,a=ok,t=total_eps: (
                self.tree.set(i,"状态",s), self.tree.set(i,"进度",f"{a}/{t}"),
                self.tree.set(i,"速度","—"), self.tree.set(i,"ETA","—")))
            self._log(f"完成: {anime['name']} {ok}/{total_eps}")
            self._save_stats(anime['name'], status, url=anime.get('url', ''))

            # 完成后设置进度条100%并延迟移除
            self.frame.after(0, lambda n=anime["name"]: self._update_prog_bar(n, 100))
            self.frame.after(3000, lambda n=anime["name"]: self._remove_prog_bar(n))

        self._downloading=False
        spd = f"{self.stats['bytes']/max(1,time.time()-t0)/1048576:.1f} MB/s" if self.stats['bytes']>0 else "0 MB/s"
        self._save_stats(speed=spd)
        self._set_status(f"✅ 全部完成 · {self.stats['ok']}成功 {self.stats['fail']}失败")
        self.frame.after(0,lambda: self.lbl_stats.config(
            text=f"{self.stats['ok']} 成功 · {self.stats['fail']} 失败 · {self._format_size(self.stats['bytes'])}"))

    def _download_ep(self, v, s, n, epf, item, anime_name=""):
        if self._cancel: raise Exception("cancelled")
        active_site = self._get_active_domain() if hasattr(self, 'domain_var') else SITE
        r=self.session.get(f"{active_site}/watch/{v}/{s}/{n}.html",verify=False,timeout=15)
        if self._cancel: raise Exception("cancelled")
        # 提取player_aaaa JSON（支持嵌套对象）
        _idx = r.text.find('player_aaaa=')
        if _idx < 0: raise Exception("player_aaaa not found")
        _start = _idx + len('player_aaaa=')
        _depth = 0; _end = _start
        for _i in range(_start, min(_start+5000, len(r.text))):
            if r.text[_i] == '{': _depth += 1
            elif r.text[_i] == '}':
                _depth -= 1
                if _depth == 0: _end = _i + 1; break
        pm = type('obj', (object,), {'group': lambda self, n: r.text[_start:_end]})()
        if not pm: raise Exception("player not found")
        pd=json.loads(pm.group(1).replace('\\\/','/'))
        url=pd.get('url','')
        if not url: raise Exception("url empty")
        if self._cancel: raise Exception("cancelled")
        # 先尝试HEAD请求判断是否重定向
        try:
            h = self.session.head(url, allow_redirects=False, verify=False, timeout=10)
            if h.status_code in (301, 302):
                real = h.headers.get('Location', url)
            else:
                real = url
        except:
            real = url
        if self._cancel: raise Exception("cancelled")
        r2=self.session.get(real,stream=True,verify=False,timeout=(10,60))
        if r2.status_code!=200: raise Exception(f"HTTP {r2.status_code}")

        total_size = int(r2.headers.get('content-length', 0))
        t0=time.time(); dl=0; last_ui_update=0
        with open(epf,'wb') as f:
            for ch in r2.iter_content(CHUNK_SIZE):
                if self._cancel: raise Exception("cancelled")
                f.write(ch); dl+=len(ch); self.stats["bytes"]+=len(ch)
                now=time.time()
                if now-last_ui_update>=0.5:
                    spd=dl/max(0.01,now-t0)/1048576
                    eta=int((total_size-dl)/max(1,dl/max(0.01,now-t0))) if total_size>0 else 0
                    pct=int(dl*100/total_size) if total_size>0 else 0
                    self.frame.after(0,lambda i=item,s=spd,e=eta,p=pct:(
                        self.tree.set(i,"速度",f"{s:.1f}MB/s"),
                        self.tree.set(i,"ETA",f"{e//60}:{e%60:02d}" if e<3600 else f"{e//3600}h{(e%3600)//60:02d}m")))
                    last_ui_update=now
        if os.path.getsize(epf)<50*1024*1024:
            os.remove(epf); raise Exception("file too small (<50MB)")

    def _download_anich_ep(self, bangumi_id, ep_sort, epf, item, anime_name=""):
        """下载AniCh单集（MP4直链或m3u8）"""
        if self._cancel: raise Exception("cancelled")
        m3u8_url = self._get_anich_m3u8(bangumi_id, ep_sort)
        if not m3u8_url: raise Exception("video URL not found")
        if self._cancel: raise Exception("cancelled")

        if '.mp4' in m3u8_url and '.m3u8' not in m3u8_url:
            # MP4直链：用requests下载
            r = self.session.get(m3u8_url, stream=True, verify=False, timeout=1800)
            if r.status_code != 200: raise Exception(f"HTTP {r.status_code}")
            total_size = int(r.headers.get('content-length', 0))
            t0 = time.time(); dl = 0; last_ui_update = 0
            with open(epf, 'wb') as f:
                for ch in r.iter_content(CHUNK_SIZE):
                    if self._cancel:
                        try: os.remove(epf)
                        except: pass
                        raise Exception("cancelled")
                    f.write(ch); dl += len(ch); self.stats["bytes"] += len(ch)
                    now = time.time()
                    if now - last_ui_update >= 0.5:
                        elapsed = now - t0
                        speed = dl/elapsed if elapsed>0 else 0
                        spd_mb = speed/1048576
                        spd_str = f"{spd_mb:.1f} MB/s"
                        pct = min(99, int(dl*100/total_size)) if total_size > 0 else 0
                        remaining = (total_size-dl)/speed if total_size>0 and speed>0 else 0
                        eta = self._format_eta(remaining)
                        self.frame.after(0, self._update_speed_ui, item, spd_str, eta, pct, anime_name)
                        last_ui_update = now

        # 下载完成，强制显示100%
        if os.path.getsize(epf) < 1048576:
            os.remove(epf); raise Exception("file too small (<1MB)")

        # 文件完整性检测
        ok, msg = self._check_file(epf)
        if not ok:
            self._log(f"  ⚠️ ep{ep_sort} 文件损坏: {msg}, 删除重下")
            try: os.remove(epf)
            except: pass
            raise Exception(f"file corrupted: {msg}")

        self.frame.after(0, self._update_speed_ui, item, "—", "—", 100, anime_name)
        self._log(f"  ep{ep_sort} {self._format_size(os.path.getsize(epf))} OK")
        return True

    def _update_speed_ui(self, item, spd_str, eta, pct, anime_name=""):
        """主线程更新速度/进度UI"""
        try:
            self.lbl_speed.config(text=f"⬇ {spd_str}")
        except: pass
        try:
            self.tree.set(item, "速度", spd_str)
            self.tree.set(item, "ETA", eta)
        except: pass
        try:
            self.progress.set(pct)
        except: pass
        # 更新多任务进度条
        if anime_name:
            try:
                self._update_prog_bar(anime_name, pct)
            except: pass

    def _set_status(self, t):
        try: self.frame.after(0,lambda: self.lbl_status.config(text=t))
        except: pass
