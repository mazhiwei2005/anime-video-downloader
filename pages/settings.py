#!/usr/bin/env python3
"""⚙️ 设置 - 全局配置管理"""
import tkinter as tk
from tkinter import filedialog, messagebox
import os, json

class SettingsPage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self.config_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
        self._load_config()
        self._build()

    def show(self): pass
    def hide(self): pass

    def _load_config(self):
        """加载配置"""
        default = {
            "download_dir": os.path.join(os.path.expanduser("~"), "Downloads", "稀饭下载"),
            "output_dir": os.path.join(os.path.expanduser("~"), "Videos"),
            "ffmpeg_path": "ffmpeg",
            "ffprobe_path": "ffprobe",
            "default_codec": "h265",
            "default_crf": 18,
            "default_preset": "fast",
            "concurrent_downloads": 3,
            "retry_count": 3,
            "auto_subfolder": True,
            "filename_format": "第{ep}集",
            "gpu_acceleration": True,
            "theme": "light",
            "anime_domains": [
                {"name": "稀饭动漫", "url": "https://anime.xifanacg.com", "enabled": True},
                {"name": "BimiCG", "url": "https://bimiacg14.net", "enabled": True},
            ],
            "active_domain": "https://anime.xifanacg.com",
        }
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                default.update(saved)
        except: pass
        self.config = default

    def _save_config(self):
        """保存配置"""
        # 从UI更新配置
        self.config["download_dir"] = self.dir_dl.get()
        self.config["output_dir"] = self.dir_out.get()
        self.config["ffmpeg_path"] = self.ffmpeg_path.get()
        self.config["default_codec"] = self.codec.get()
        self.config["default_crf"] = self.crf.get()
        self.config["default_preset"] = self.preset.get()
        self.config["concurrent_downloads"] = self.concurrent.get()
        self.config["retry_count"] = self.retry.get()
        self.config["auto_subfolder"] = self.auto_sub.get()
        self.config["gpu_acceleration"] = self.gpu.get()

        # 保存域名配置
        self._save_domains()

        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("保存成功", "配置已保存!")

    def _build(self):
        C = self.C
        from main import GlowButton

        tk.Label(self.frame, text="⚙️ 设置", font=("微软雅黑", 16, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=24, pady=(20,4))
        tk.Label(self.frame, text="全局配置 - 修改后点击保存", font=("微软雅黑", 10),
                 bg=C["bg"], fg=C["text2"]).pack(anchor="w", padx=24, pady=(0,16))

        # ── 目录设置 ──
        card1 = tk.LabelFrame(self.frame, text="📁 目录设置", font=("微软雅黑", 11, "bold"),
                              bg=C["card"], fg=C["text"], padx=16, pady=12)
        card1.pack(fill=tk.X, padx=24, pady=(0,12))

        r = tk.Frame(card1, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="下载目录:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.dir_dl = tk.StringVar(value=self.config["download_dir"])
        tk.Entry(r, textvariable=self.dir_dl, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "选择", lambda: self._pick_dir(self.dir_dl), "secondary", 70, 28).pack(side=tk.LEFT)

        r = tk.Frame(card1, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="输出目录:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.dir_out = tk.StringVar(value=self.config["output_dir"])
        tk.Entry(r, textvariable=self.dir_out, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "选择", lambda: self._pick_dir(self.dir_out), "secondary", 70, 28).pack(side=tk.LEFT)

        r = tk.Frame(card1, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="FFmpeg路径:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.ffmpeg_path = tk.StringVar(value=self.config["ffmpeg_path"])
        tk.Entry(r, textvariable=self.ffmpeg_path, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "测试", self._test_ffmpeg, "secondary", 70, 28).pack(side=tk.LEFT)

        # ── 视频编码 ──
        card2 = tk.LabelFrame(self.frame, text="🎬 视频编码", font=("微软雅黑", 11, "bold"),
                              bg=C["card"], fg=C["text"], padx=16, pady=12)
        card2.pack(fill=tk.X, padx=24, pady=(0,12))

        r = tk.Frame(card2, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="默认编码:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.codec = tk.StringVar(value=self.config["default_codec"])
        for v in ["h264", "h265", "copy"]:
            tk.Radiobutton(r, text=v.upper(), variable=self.codec, value=v,
                          font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)

        r = tk.Frame(card2, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="CRF质量:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.crf = tk.IntVar(value=self.config["default_crf"])
        tk.Scale(r, from_=0, to=51, orient=tk.HORIZONTAL, variable=self.crf,
                bg=C["card"], length=300).pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="(0=无损, 18=高质量, 28=默认)", font=("微软雅黑", 9),
                 bg=C["card"], fg="#999").pack(side=tk.LEFT, padx=4)

        r = tk.Frame(card2, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="预设:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.preset = tk.StringVar(value=self.config["default_preset"])
        for v in ["ultrafast", "fast", "medium", "slow"]:
            tk.Radiobutton(r, text=v, variable=self.preset, value=v,
                          font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)

        # ── 下载设置 ──
        card3 = tk.LabelFrame(self.frame, text="⬇️ 下载设置", font=("微软雅黑", 11, "bold"),
                              bg=C["card"], fg=C["text"], padx=16, pady=12)
        card3.pack(fill=tk.X, padx=24, pady=(0,12))

        r = tk.Frame(card3, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="并发下载数:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.concurrent = tk.IntVar(value=self.config["concurrent_downloads"])
        tk.Scale(r, from_=1, to=8, orient=tk.HORIZONTAL, variable=self.concurrent,
                bg=C["card"], length=200).pack(side=tk.LEFT, padx=8)

        r = tk.Frame(card3, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="失败重试:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.retry = tk.IntVar(value=self.config["retry_count"])
        tk.Scale(r, from_=0, to=10, orient=tk.HORIZONTAL, variable=self.retry,
                bg=C["card"], length=200).pack(side=tk.LEFT, padx=8)

        r = tk.Frame(card3, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        self.auto_sub = tk.BooleanVar(value=self.config["auto_subfolder"])
        tk.Checkbutton(r, text="自动创建子文件夹", variable=self.auto_sub,
                      font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=8)
        self.gpu = tk.BooleanVar(value=self.config["gpu_acceleration"])
        tk.Checkbutton(r, text="GPU加速(NVENC)", variable=self.gpu,
                      font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=16)

        # ── 域名管理 ──
        card4 = tk.LabelFrame(self.frame, text="🌐 域名管理", font=("微软雅黑", 11, "bold"),
                              bg=C["card"], fg=C["text"], padx=16, pady=12)
        card4.pack(fill=tk.X, padx=24, pady=(0,12))

        # 当前域名显示
        r = tk.Frame(card4, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="当前域名:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="w").pack(side=tk.LEFT)
        self.active_domain = tk.StringVar(value=self.config.get("active_domain", "https://anime.xifanacg.com"))
        self.domain_label = tk.Label(r, textvariable=self.active_domain, font=("Consolas", 10), bg=C["card"], fg=C["primary"])
        self.domain_label.pack(side=tk.LEFT, padx=8)

        # 域名列表
        r = tk.Frame(card4, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="域名列表:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"], width=12, anchor="nw").pack(side=tk.LEFT, anchor="n")

        # 域名列表框
        list_frame = tk.Frame(r, bg=C["card"])
        list_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)

        self.domain_listbox = tk.Listbox(list_frame, height=4, font=("Consolas", 10), bg="#F6F8FA",
                                         selectbackground=C["primary"], selectforeground="white")
        self.domain_listbox.pack(fill=tk.X)

        # 域名操作按钮
        btn_frame = tk.Frame(card4, bg=C["card"])
        btn_frame.pack(fill=tk.X, pady=(8,4))

        tk.Label(btn_frame, text="名称:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.domain_name_entry = tk.Entry(btn_frame, font=("微软雅黑", 10), bg="#F6F8FA", width=10)
        self.domain_name_entry.pack(side=tk.LEFT, padx=4)

        tk.Label(btn_frame, text="URL:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(8,0))
        self.domain_url_entry = tk.Entry(btn_frame, font=("微软雅黑", 10), bg="#F6F8FA", width=30)
        self.domain_url_entry.pack(side=tk.LEFT, padx=4)

        GlowButton(btn_frame, "➕ 添加", self._add_domain, "success", 70, 28).pack(side=tk.LEFT, padx=4)
        GlowButton(btn_frame, "🗑 删除", self._delete_domain, "danger", 70, 28).pack(side=tk.LEFT, padx=4)
        GlowButton(btn_frame, "✅ 设为当前", self._set_active_domain, "primary", 90, 28).pack(side=tk.LEFT, padx=4)
        GlowButton(btn_frame, "🔍 测试", self._test_domain, "secondary", 70, 28).pack(side=tk.LEFT, padx=4)

        # 加载域名列表
        self._load_domain_list()

        # ── 保存按钮 ──
        btn = tk.Frame(self.frame, bg=C["bg"])
        btn.pack(fill=tk.X, padx=24, pady=16)
        GlowButton(btn, "💾 保存配置", self._save_config, "success", 130, 44).pack(side=tk.LEFT)
        GlowButton(btn, "🔄 恢复默认", self._reset, "danger", 110, 44).pack(side=tk.LEFT, padx=12)
        GlowButton(btn, "📂 打开配置", self._open_config, "secondary", 110, 44).pack(side=tk.LEFT)

    def _pick_dir(self, var):
        d = filedialog.askdirectory()
        if d: var.set(d)

    def _test_ffmpeg(self):
        try:
            import subprocess
            r = subprocess.run(f'"{self.ffmpeg_path.get()}" -version', shell=True, capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                ver = r.stdout.split('\n')[0]
                messagebox.showinfo("FFmpeg", f"✅ 正常\n{ver}")
            else:
                messagebox.showerror("FFmpeg", "❌ 无法执行")
        except Exception as e:
            messagebox.showerror("FFmpeg", f"❌ {e}")

    def _reset(self):
        if messagebox.askyesno("确认", "恢复所有设置为默认值?"):
            os.remove(self.config_file)
            messagebox.showinfo("完成", "已恢复默认，请重启软件")

    def _open_config(self):
        if os.path.exists(self.config_file):
            os.startfile(self.config_file)
        else:
            messagebox.showinfo("提示", "配置文件不存在，先保存一次")

    # ── 域名管理方法 ──

    def _load_domain_list(self):
        """加载域名列表到UI"""
        self.domain_listbox.delete(0, tk.END)
        domains = self.config.get("anime_domains", [])
        for d in domains:
            status = "✅" if d.get("enabled", True) else "❌"
            active = " ⭐" if d.get("url") == self.config.get("active_domain") else ""
            self.domain_listbox.insert(tk.END, f"{status} {d['name']}: {d['url']}{active}")

    def _add_domain(self):
        """添加新域名"""
        name = self.domain_name_entry.get().strip()
        url = self.domain_url_entry.get().strip()

        if not name or not url:
            messagebox.showwarning("提示", "请输入域名名称和URL")
            return

        # 确保URL格式正确
        if not url.startswith("http"):
            url = "https://" + url

        # 检查是否已存在
        domains = self.config.get("anime_domains", [])
        for d in domains:
            if d["url"] == url:
                messagebox.showwarning("提示", "该域名已存在")
                return

        # 添加到列表
        domains.append({"name": name, "url": url, "enabled": True})
        self.config["anime_domains"] = domains

        # 清空输入框
        self.domain_name_entry.delete(0, tk.END)
        self.domain_url_entry.delete(0, tk.END)

        # 刷新列表
        self._load_domain_list()
        messagebox.showinfo("成功", f"已添加域名: {name}")

    def _delete_domain(self):
        """删除选中的域名"""
        selection = self.domain_listbox.curselection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要删除的域名")
            return

        idx = selection[0]
        domains = self.config.get("anime_domains", [])

        if idx >= len(domains):
            return

        domain = domains[idx]

        # 不能删除当前正在使用的域名
        if domain["url"] == self.config.get("active_domain"):
            messagebox.showwarning("提示", "不能删除当前正在使用的域名")
            return

        if messagebox.askyesno("确认", f"确定删除域名 {domain['name']}?"):
            domains.pop(idx)
            self.config["anime_domains"] = domains
            self._load_domain_list()

    def _set_active_domain(self):
        """设置选中的域名为当前域名"""
        selection = self.domain_listbox.curselection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要使用的域名")
            return

        idx = selection[0]
        domains = self.config.get("anime_domains", [])

        if idx >= len(domains):
            return

        domain = domains[idx]
        self.config["active_domain"] = domain["url"]
        self.active_domain.set(domain["url"])

        # 刷新列表显示
        self._load_domain_list()
        messagebox.showinfo("成功", f"已切换到: {domain['name']}\n{domain['url']}")

    def _test_domain(self):
        """测试选中的域名是否可访问"""
        selection = self.domain_listbox.curselection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要测试的域名")
            return

        idx = selection[0]
        domains = self.config.get("anime_domains", [])

        if idx >= len(domains):
            return

        domain = domains[idx]
        url = domain["url"]

        # 测试连接
        try:
            import urllib.request
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            if resp.status == 200:
                messagebox.showinfo("测试成功", f"✅ {domain['name']}\n{url}\n\n可正常访问")
            else:
                messagebox.showwarning("测试失败", f"⚠️ {domain['name']}\n{url}\n\n返回状态码: {resp.status}")
        except Exception as e:
            messagebox.showerror("测试失败", f"❌ {domain['name']}\n{url}\n\n错误: {str(e)}")

    def _save_domains(self):
        """保存域名配置"""
        # 域名列表已经在_add_domain/_delete_domain/_set_active_domain中更新了
        # 这里只需要确保active_domain被保存
        self.config["active_domain"] = self.active_domain.get()
