#!/usr/bin/env python3
"""视频套框工具 - 模板叠加 + 片头片尾"""
import os, subprocess, json, tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading

class VideoFramePage:
    def __init__(self, parent, C):
        self.C = C
        self.frame = tk.Frame(parent, bg=C["bg"])
        self.template_path = None
        self.video_files = []
        self.output_dir = None
        self.intro_path = None
        self.outro_path = None
        self._processing = False
        self._cancel = False
        # 视频在模板中的位置
        self.region_x = tk.StringVar(value="100")
        self.region_y = tk.StringVar(value="100")
        self.region_w = tk.StringVar(value="1280")
        self.region_h = tk.StringVar(value="720")
        self._build()

    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton, GlowProgress

        cv = tk.Canvas(self.frame, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(self.frame, orient="vertical", command=cv.yview)
        sf = tk.Frame(cv, bg=C["bg"])
        sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0), window=sf, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-1*(e.delta/120)),"units"))

        PAD = 24
        gpu = "✅ NVENC" if self._check_gpu() else "⚠ CPU"

        # 模板选择
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(PAD,12))
        tk.Label(card, text="🖼️ 模板设置", font=("微软雅黑", 13, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w")
        tk.Label(card, text=f"GPU: {gpu}  ·  支持图片/视频模板，视频自动套框",
                 font=("微软雅黑", 9), bg=C["card"], fg=C["text3"]).pack(anchor="w", pady=(0,10))

        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        GlowButton(r, "🖼 选择模板", self._pick_template, "primary", 120, 36).pack(side=tk.LEFT)
        self.lbl_template = tk.Label(r, text="未选择模板（图片或视频）",
                                     font=("微软雅黑", 10), bg=C["card"], fg=C["text3"])
        self.lbl_template.pack(side=tk.LEFT, padx=12)

        # 预览区
        self.preview = tk.Frame(sf, bg="#1A1A2E", height=280)
        self.preview.pack(fill=tk.X, padx=PAD, pady=(0,12))
        self.preview.pack_propagate(False)
        self.preview_label = tk.Label(self.preview, text="📐 模板预览区域\n选择模板后在此预览",
                                      font=("微软雅黑", 13), bg="#1A1A2E", fg="#4A4A6A")
        self.preview_label.pack(expand=True)

        # 视频区域坐标
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(0,12))
        tk.Label(card, text="📐 视频放置区域", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w")
        tk.Label(card, text="视频将在模板中此区域显示（可手动调整或框选）",
                 font=("微软雅黑", 9), bg=C["card"], fg=C["text3"]).pack(anchor="w", pady=(0,8))

        grid = tk.Frame(card, bg=C["card"])
        grid.pack(fill=tk.X)
        for i, (label, var) in enumerate([
            ("X:", self.region_x), ("Y:", self.region_y),
            ("宽度:", self.region_w), ("高度:", self.region_h)
        ]):
            tk.Label(grid, text=label, font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).grid(row=i//2, column=(i%2)*2, sticky="e", padx=4, pady=3)
            tk.Entry(grid, textvariable=var, width=8, font=("Consolas", 10),
                     bg="#F6F8FA", relief="flat").grid(row=i//2, column=(i%2)*2+1, padx=4, pady=3)

        GlowButton(card, "✂ 框选区域（从预览图）", self._roi_select, "secondary", 180, 32).pack(anchor="w", pady=(8,0))

        # 片头片尾
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(0,12))
        tk.Label(card, text="🎬 片头片尾（自适应分辨率）", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        for label, attr, lbl_attr in [("▶ 片头", "intro", "lbl_intro"), ("⏹ 片尾", "outro", "lbl_outro")]:
            r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=3)
            GlowButton(r, label, lambda a=attr: self._pick_media(a), "secondary", 100, 30).pack(side=tk.LEFT)
            lbl = tk.Label(r, text="未选择", font=("微软雅黑", 10), bg=C["card"], fg=C["text3"])
            lbl.pack(side=tk.LEFT, padx=12)
            setattr(self, lbl_attr, lbl)
            GlowButton(r, "清除", lambda a=attr: self._clear_media(a), "secondary", 60, 28).pack(side=tk.LEFT)

        # 视频列表
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(0,12))
        tk.Label(card, text="📋 待处理视频", font=("微软雅黑", 12, "bold"),
                 bg=C["card"], fg=C["text"]).pack(anchor="w", pady=(0,8))

        bf = tk.Frame(card, bg=C["card"])
        bf.pack(fill=tk.X, pady=(0,8))
        GlowButton(bf, "🎬 添加视频", self._add_videos, "primary", 110, 32).pack(side=tk.LEFT, padx=(0,6))
        GlowButton(bf, "📁 文件夹导入", self._import_folder, "secondary", 110, 32).pack(side=tk.LEFT, padx=(0,6))
        GlowButton(bf, "🗑 清空", self._clear_list, "secondary", 70, 32).pack(side=tk.LEFT)

        self.listbox = tk.Listbox(card, font=("微软雅黑", 10), height=6, selectmode=tk.EXTENDED)
        self.listbox.pack(fill=tk.X)
        self.lbl_count = tk.Label(card, text="0 个视频", font=("微软雅黑", 9),
                                  bg=C["card"], fg=C["text3"])
        self.lbl_count.pack(anchor="w", pady=(4,0))

        # 输出 + 控制
        card = tk.Frame(sf, bg=C["card"], padx=20, pady=16)
        card.pack(fill=tk.X, padx=PAD, pady=(0,12))

        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=(0,8))
        tk.Label(r, text="💾 输出目录", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.out_var = tk.StringVar()
        tk.Entry(r, textvariable=self.out_var, font=("微软雅黑", 10), bg="#F6F8FA",
                 relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "浏览", self._pick_out, "secondary", 70, 28).pack(side=tk.LEFT)

        r = tk.Frame(card, bg=C["card"]); r.pack(fill=tk.X, pady=(0,8))
        GlowButton(r, "🚀 开始套框", self._start, "success", 140, 44).pack(side=tk.LEFT, padx=(0,10))
        GlowButton(r, "⏹ 停止", self._stop, "danger", 80, 44).pack(side=tk.LEFT)

        self.progress = GlowProgress(card, width=600, height=18)
        self.progress.pack(fill=tk.X, pady=(8,4))
        self.lbl_status = tk.Label(card, text="就绪", font=("微软雅黑", 10),
                                   bg=C["primary_light"], fg=C["primary"], padx=12, pady=6)
        self.lbl_status.pack(fill=tk.X)

        self.log_text = tk.Text(sf, height=5, font=("Consolas", 9), bg="#F6F8FA")
        self.log_text.pack(fill=tk.X, padx=PAD, pady=(0,20))

    def _check_gpu(self):
        try:
            r = subprocess.run(['ffmpeg','-encoders'], capture_output=True, text=True, timeout=5)
            return 'h264_nvenc' in r.stdout or 'hevc_nvenc' in r.stdout
        except: return False

    def _pick_template(self):
        p = filedialog.askopenfilename(filetypes=[("模板","*.png *.jpg *.jpeg *.bmp *.mp4 *.mkv *.avi"),("所有","*.*")])
        if not p: return
        self.template_path = p
        name = os.path.basename(p)
        ext = os.path.splitext(p)[1].lower()
        typ = "视频模板" if ext in ('.mp4','.mkv','.avi','.mov') else "图片模板"
        self.lbl_template.config(text=f"{typ}: {name}", fg="black")
        self._log(f"模板: {name} ({typ})")
        # 获取模板分辨率
        info = self._get_info(p)
        if info:
            w, h = info.get('width', 1920), info.get('height', 1080)
            self.region_w.set(str(w))
            self.region_h.set(str(h))
            self._log(f"模板分辨率: {w}x{h}")

    def _roi_select(self):
        messagebox.showinfo("框选", "请手动输入视频放置区域的 X/Y/宽/高\n或使用图片编辑软件测量模板中的视频区域坐标")

    def _pick_media(self, which):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi *.mov")])
        if not p: return
        setattr(self, f"{which}_path", p)
        getattr(self, f"lbl_{which}").config(text=os.path.basename(p), fg="black")

    def _clear_media(self, which):
        setattr(self, f"{which}_path", None)
        getattr(self, f"lbl_{which}").config(text="未选择", fg="gray")

    def _add_videos(self):
        files = filedialog.askopenfilenames(filetypes=[("视频","*.mp4 *.mkv *.avi *.mov *.flv")])
        for f in files:
            if f not in self.video_files:
                self.video_files.append(f)
                self.listbox.insert(tk.END, os.path.basename(f))
        self.lbl_count.config(text=f"{len(self.video_files)} 个视频")

    def _import_folder(self):
        d = filedialog.askdirectory()
        if not d: return
        exts = ('.mp4','.mkv','.avi','.mov','.flv')
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(exts):
                fp = os.path.join(d, f)
                if fp not in self.video_files:
                    self.video_files.append(fp)
                    self.listbox.insert(tk.END, f)
        self.lbl_count.config(text=f"{len(self.video_files)} 个视频")

    def _clear_list(self):
        self.video_files.clear()
        self.listbox.delete(0, tk.END)
        self.lbl_count.config(text="0 个视频")

    def _pick_out(self):
        p = filedialog.askdirectory()
        if p: self.output_dir = p; self.out_var.set(p)

    def _start(self):
        if not self.template_path: messagebox.showwarning("提示","请选择模板"); return
        if not self.video_files: messagebox.showwarning("提示","请添加视频"); return
        if not self.output_dir: messagebox.showwarning("提示","请选择输出目录"); return
        self._processing = True; self._cancel = False
        self.log_text.delete(1.0, tk.END)
        threading.Thread(target=self._run, daemon=True).start()

    def _stop(self): self._cancel = True; self._processing = False

    def _run(self):
        tmpl = self.template_path
        ox, oy = self.region_x.get(), self.region_y.get()
        rw, rh = self.region_w.get(), self.region_h.get()
        total = len(self.video_files)

        for i, vf in enumerate(self.video_files):
            if self._cancel: break
            name = os.path.splitext(os.path.basename(vf))[0]
            out = os.path.join(self.output_dir, f"{name}_套框.mp4")
            self._log(f"[{i+1}/{total}] {os.path.basename(vf)}")
            self._set_status(f"处理中 {i+1}/{total}...")

            try:
                # 片头 → 主视频(套框) → 片尾 → 合并输出
                parts = []

                # 主视频套框
                tmp_main = os.path.join(self.output_dir, f"_tmp_main_{i}.mp4")
                tmpl_esc = tmpl.replace("\\","/").replace(":","\\:")
                vf_esc = vf.replace("\\","/").replace(":","\\:")

                # 判断模板类型
                ext = os.path.splitext(tmpl)[1].lower()
                if ext in ('.mp4','.mkv','.avi','.mov'):
                    # 视频模板: overlay主视频到模板上
                    cmd = ['ffmpeg','-y','-i',tmpl,'-i',vf,
                           '-filter_complex',
                           f'[1:v]scale={rw}:{rh}[v];[0:v][v]overlay={ox}:{oy}:shortest=1',
                           '-c:v','libx264','-crf','18','-preset','fast',
                           '-c:a','copy','-shortest',tmp_main]
                else:
                    # 图片模板: 循环图片作为背景
                    cmd = ['ffmpeg','-y',
                           '-loop','1','-i',tmpl,'-i',vf,
                           '-filter_complex',
                           f'[1:v]scale={rw}:{rh}[v];[0:v][v]overlay={ox}:{oy}:shortest=1',
                           '-c:v','libx264','-crf','18','-preset','fast',
                           '-c:a','copy','-shortest',tmp_main]

                r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
                if r.returncode != 0:
                    self._log(f"  ✗ 套框失败: {r.stderr[:150]}")
                    continue

                # 拼接片头片尾
                parts_to_concat = []
                if self.intro_path:
                    parts_to_concat.append(self.intro_path)
                parts_to_concat.append(tmp_main)
                if self.outro_path:
                    parts_to_concat.append(self.outro_path)

                if len(parts_to_concat) > 1:
                    import tempfile
                    lf = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8')
                    for p in parts_to_concat:
                        safe_p = p.replace("'", "'\\''").replace(os.sep, "/")
                        lf.write(f"file '{safe_p}'\n")
                    lf.close()
                    cmd2 = ['ffmpeg','-y','-f','concat','-safe','0','-i',lf.name,
                            '-c:v','libx264','-crf','18','-preset','fast',
                            '-c:a','flac',out]
                    r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=7200)
                    os.remove(lf.name)
                    try: os.remove(tmp_main)
                    except: pass
                    if r2.returncode == 0:
                        self._log(f"  ✓ 完成（含片头尾）")
                    else:
                        self._log(f"  ✗ 拼接失败: {r2.stderr[:100]}")
                        continue
                else:
                    os.rename(tmp_main, out)
                    self._log(f"  ✓ 完成")

            except Exception as e:
                self._log(f"  ✗ 异常: {e}")

            self.frame.after(0, lambda p=(i+1)/total*100: self.progress.set(p))

        self._processing = False
        self._set_status("✅ 全部完成!")
        self._log("处理结束!")

    def _get_info(self, path):
        try:
            r = subprocess.run(['ffprobe','-v','quiet','-print_format','json','-show_streams','-i',path],
                               capture_output=True, timeout=30, text=True)
            data = json.loads(r.stdout)
            for s in data.get('streams',[]):
                if s['codec_type']=='video':
                    return {'width':int(s.get('width',1920)),'height':int(s.get('height',1080))}
        except: pass
        return None

    def _log(self, msg):
        self.frame.after(0, lambda: (self.log_text.insert(tk.END, msg+"\n"), self.log_text.see(tk.END)))

    def _set_status(self, t):
        self.frame.after(0, lambda: self.lbl_status.config(text=t))
