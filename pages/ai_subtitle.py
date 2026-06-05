#!/usr/bin/env python3
"""AI字幕生成 - 支持双语字幕"""
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os, subprocess, threading, time

class AISubtitlePage:
    def __init__(self, parent, C):
        self.C = C; self.frame = tk.Frame(parent, bg=C["bg"])
        self._running = False
        self._build()
    def show(self): pass
    def hide(self): pass

    def _build(self):
        C = self.C
        from main import GlowButton, GlowProgress

        tk.Label(self.frame, text="🤖 AI字幕生成", font=("微软雅黑", 16, "bold"),
                 bg=C["bg"], fg=C["text"]).pack(anchor="w", padx=24, pady=(20,4))
        tk.Label(self.frame, text="使用 faster-whisper 自动识别语音并生成字幕（支持双语）",
                 font=("微软雅黑", 10), bg=C["bg"], fg=C["text2"]).pack(anchor="w", padx=24, pady=(0,16))

        # ── 设置卡片 ──
        sf = tk.Frame(self.frame, bg=C["card"], padx=20, pady=16)
        sf.pack(fill=tk.X, padx=24, pady=(0,12))

        # 视频文件
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="视频文件:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.file_var = tk.StringVar()
        tk.Entry(r, textvariable=self.file_var, font=("微软雅黑", 10), bg="#F6F8FA", relief="flat").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        GlowButton(r, "选择", self._pick, "secondary", 70, 28).pack(side=tk.LEFT)

        # 源语言 + 模型
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="源语言:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.lang = tk.StringVar(value="ja")
        ttk.Combobox(r, textvariable=self.lang, values=["ja","zh","en","ko","auto"], width=8, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="模型:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.model = tk.StringVar(value="medium")
        ttk.Combobox(r, textvariable=self.model, values=["tiny","base","small","medium","large-v3"], width=10, state="readonly").pack(side=tk.LEFT, padx=8)

        # 翻译选项
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        self.translate = tk.BooleanVar(value=False)
        tk.Checkbutton(r, text="翻译字幕", variable=self.translate, font=("微软雅黑", 10)).pack(side=tk.LEFT)
        tk.Label(r, text="目标:", font=("微软雅黑", 10), bg=C["card"]).pack(side=tk.LEFT, padx=(16,0))
        self.target = tk.StringVar(value="zh")
        ttk.Combobox(r, textvariable=self.target, values=["zh","en","ja","ko"], width=6, state="readonly").pack(side=tk.LEFT, padx=8)

        # 输出格式
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="输出:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.output_mode = tk.StringVar(value="bilingual")
        ttk.Combobox(r, textvariable=self.output_mode, 
                     values=["bilingual","original_only","translated_only"], 
                     width=15, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="(bilingual=双语, original_only=仅原文, translated_only=仅译文)", 
                 font=("微软雅黑", 9), bg=C["card"], fg="#999").pack(side=tk.LEFT, padx=8)
        
        # 双语显示样式
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="双语样式:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.bilingual_style = tk.StringVar(value="上下")
        ttk.Combobox(r, textvariable=self.bilingual_style, 
                     values=["上下","中文字幕优先","原文注释"], 
                     width=12, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="上下=两行显示, 中文字幕优先=中文在上, 原文注释=中文后括号原文", 
                 font=("微软雅黑", 9), bg=C["card"], fg="#999").pack(side=tk.LEFT, padx=8)
        
        # 烧录选项
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        self.burn_sub = tk.BooleanVar(value=False)
        tk.Checkbutton(r, text="烧录字幕到视频", variable=self.burn_sub, 
                       font=("微软雅黑", 10)).pack(side=tk.LEFT)
        tk.Label(r, text="(生成带字幕的MP4文件)", 
                 font=("微软雅黑", 9), bg=C["card"], fg="#999").pack(side=tk.LEFT, padx=8)
        
        # 字幕样式
        r = tk.Frame(sf, bg=C["card"]); r.pack(fill=tk.X, pady=4)
        tk.Label(r, text="字幕字号:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT)
        self.font_size = tk.StringVar(value="24")
        ttk.Combobox(r, textvariable=self.font_size, 
                     values=["16","20","24","28","32","36","40"], 
                     width=6, state="readonly").pack(side=tk.LEFT, padx=8)
        tk.Label(r, text="字幕位置:", font=("微软雅黑", 10), bg=C["card"], fg=C["text2"]).pack(side=tk.LEFT, padx=(16,0))
        self.sub_position = tk.StringVar(value="底部")
        ttk.Combobox(r, textvariable=self.sub_position, 
                     values=["底部","顶部","居中"], 
                     width=6, state="readonly").pack(side=tk.LEFT, padx=8)

        # 进度
        self.progress = GlowProgress(self.frame, width=600, height=18)
        self.progress.pack(fill=tk.X, padx=24, pady=8)

        # 按钮
        btn_frame = tk.Frame(self.frame, bg=C["bg"])
        btn_frame.pack(fill=tk.X, padx=24, pady=8, anchor="w")
        GlowButton(btn_frame, "🤖 开始生成", self._go, "success", 140, 44).pack(side=tk.LEFT)
        GlowButton(btn_frame, "⏹ 停止", self._stop, "danger", 80, 44).pack(side=tk.LEFT, padx=8)

        # 日志
        self.log_text = tk.Text(self.frame, height=10, font=("Consolas", 9), bg="#F6F8FA")
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,16))

    def _pick(self):
        p = filedialog.askopenfilename(filetypes=[("视频","*.mp4 *.mkv *.avi *.flv *.mov")])
        if p: self.file_var.set(p)

    def _go(self):
        if not self.file_var.get():
            messagebox.showwarning("提示", "请先选择视频文件"); return
        if self._running:
            messagebox.showwarning("提示", "正在生成中..."); return
        self._running = True
        threading.Thread(target=self._run, daemon=True).start()

    def _stop(self):
        self._running = False
        self._log("⏹ 已停止")

    def _translate_text(self, text, src_lang, target_lang):
        """翻译文本"""
        try:
            import translators as ts
            # 使用有道翻译（Google/Bing被墙）
            result = ts.translate_text(text, translator='youdao', from_language=src_lang, to_language=target_lang)
            return result
        except Exception as e:
            self._log(f"  ⚠ 翻译失败: {e}")
            return text  # 翻译失败返回原文

    def _run(self):
        try:
            os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
            os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            
            from faster_whisper import WhisperModel
            
            self._log(f"📥 加载模型 {self.model.get()}...")
            self.frame.after(0, lambda: self.progress.set(10))
            
            m = WhisperModel(self.model.get(), device="cuda", compute_type="float16")
            lang = self.lang.get() if self.lang.get() != "auto" else None
            
            self._log("🎤 开始识别...")
            self.frame.after(0, lambda: self.progress.set(20))
            
            segs, info = m.transcribe(self.file_var.get(), beam_size=5, language=lang)
            self._log(f"检测语言: {info.language} ({info.language_probability:.2%})")
            
            # 预估字幕条数（每10-15秒一条）
            duration = info.duration
            estimated = int(duration / 12)  # 预估每12秒一条字幕
            self._log(f"视频时长: {int(duration//60)}分{int(duration%60)}秒, 预估约{estimated}条字幕")
            
            srt_entries = []
            total = 0
            
            for i, s in enumerate(segs, 1):
                if not self._running:
                    self._log("⏹ 用户停止")
                    return
                
                sh, sm, ss = int(s.start//3600), int(s.start%3600//60), s.start%60
                eh, em, es = int(s.end//3600), int(s.end%3600//60), s.end%60
                time_str = f"{sh:02d}:{sm:02d}:{ss:06.3f} --> {eh:02d}:{em:02d}:{es:06.3f}"
                
                original = s.text.strip()
                translated = ""
                
                # 翻译
                if self.translate.get() and original:
                    src_lang = info.language  # 检测到的语言
                    target_lang = self.target.get()
                    
                    # 语言代码映射
                    lang_map = {"zh": "zh", "en": "en", "ja": "ja", "ko": "ko"}
                    src = lang_map.get(src_lang, "auto")
                    tgt = lang_map.get(target_lang, "zh")
                    
                    if src != tgt:  # 源语言和目标语言不同才翻译
                        translated = self._translate_text(original, src, tgt)
                        if i <= 3:  # 前3条显示翻译结果
                            self._log(f"  原文: {original[:50]}...")
                            self._log(f"  译文: {translated[:50]}...")
                        elif i % 20 == 0:  # 每20条显示一次翻译进度
                            self._log(f"  [翻译中] 第{i}条: {original[:30]}...")
                
                # 根据输出模式生成字幕
                output_mode = self.output_mode.get()
                bilingual_style = self.bilingual_style.get()
                
                if output_mode == "original_only":
                    text = original
                elif output_mode == "translated_only":
                    text = translated if translated else original
                else:  # bilingual
                    if translated:
                        if bilingual_style == "上下":
                            text = f"{original}\n{translated}"
                        elif bilingual_style == "中文字幕优先":
                            # 中文在上，原文在下
                            text = f"{translated}\n{original}"
                        else:  # 原文注释
                            # 中文为主，原文用括号标注
                            text = f"{translated} ({original})"
                    else:
                        text = original
                
                srt_entries.append(f"{i}\n{time_str}\n{text}\n")
                total = i
                
                # 每条都更新进度
                if i % 5 == 0 or i <= 3:
                    self._log(f"  已处理 {i} 条...")
                    progress = min(20 + int(i / 100 * 60), 80)
                    self.frame.after(0, lambda p=progress: self.progress.set(p))
            
            # 保存SRT
            base = os.path.splitext(self.file_var.get())[0]
            output_mode = self.output_mode.get()
            
            if output_mode == "bilingual":
                suffix = "_双语"
            elif output_mode == "translated_only":
                suffix = "_译文"
            else:
                suffix = ""
            
            out_path = f"{base}{suffix}.srt"
            
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(srt_entries))
            
            self._log(f"\n✅ SRT字幕生成完成!")
            self._log(f"  共 {total} 条字幕")
            self._log(f"  输出: {out_path}")
            
            # 烧录字幕到视频
            if self.burn_sub.get():
                self._log("\n🎬 开始烧录字幕到视频...")
                self.frame.after(0, lambda: self.progress.set(85))
                
                # 获取字幕参数
                font_size = self.font_size.get()
                position = self.sub_position.get()
                
                # 字幕位置映射
                if position == "底部":
                    margin_v = 30
                elif position == "顶部":
                    margin_v = -30
                else:  # 居中
                    margin_v = 0
                
                # 生成输出视频路径
                video_base = os.path.splitext(self.file_var.get())[0]
                output_video = f"{video_base}{suffix}_字幕.mp4"
                
                # 转义SRT路径中的特殊字符
                srt_path_escaped = out_path.replace('\\', '/').replace(':', '\\:')
                
                # 构建ffmpeg命令
                # 使用ASS字幕滤镜实现更好的样式控制
                vf = f"subtitles='{srt_path_escaped}':force_style='FontSize={font_size},MarginV={margin_v},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=1'"
                
                cmd = [
                    'ffmpeg', '-y',
                    '-i', self.file_var.get(),
                    '-vf', vf,
                    '-c:v', 'h264_nvenc',  # 使用NVENC编码
                    '-preset', 'medium',
                    '-crf', '23',
                    '-c:a', 'copy',
                    output_video
                ]
                
                self._log(f"  命令: {' '.join(cmd[:6])}...")
                
                try:
                    # 运行ffmpeg
                    process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        universal_newlines=True,
                        encoding='utf-8',
                        errors='replace'
                    )
                    
                    # 读取输出并更新进度
                    for line in process.stderr:
                        if not self._running:
                            process.terminate()
                            self._log("⏹ 用户停止烧录")
                            return
                        
                        # 解析ffmpeg输出获取进度
                        if 'time=' in line:
                            try:
                                time_str = line.split('time=')[1].split(' ')[0]
                                # 解析时间 HH:MM:SS.ms
                                parts = time_str.split(':')
                                if len(parts) == 3:
                                    current_time = float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
                                    # 计算进度 (85-99%)
                                    total_duration = info.duration
                                    if total_duration > 0:
                                        burn_progress = 85 + int(current_time / total_duration * 14)
                                        self.frame.after(0, lambda p=min(burn_progress, 99): self.progress.set(p))
                            except:
                                pass
                    
                    process.wait()
                    
                    if process.returncode == 0:
                        self._log(f"\n✅ 烧录完成!")
                        self._log(f"  输出视频: {output_video}")
                        self.frame.after(0, lambda: self.progress.set(100))
                    else:
                        self._log(f"\n❌ 烧录失败，返回码: {process.returncode}")
                        # 尝试使用软件编码
                        self._log("  尝试使用软件编码...")
                        cmd[cmd.index('-c:v')] = 'libx264'
                        cmd[cmd.index('h264_nvenc')] = 'libx264'
                        process2 = subprocess.run(cmd, capture_output=True, text=True)
                        if process2.returncode == 0:
                            self._log(f"  ✅ 软件编码成功: {output_video}")
                            self.frame.after(0, lambda: self.progress.set(100))
                        else:
                            self._log(f"  ❌ 软件编码也失败了")
                
                except FileNotFoundError:
                    self._log("❌ 未找到ffmpeg，请确保已安装ffmpeg并添加到PATH")
                except Exception as e:
                    self._log(f"❌ 烧录出错: {e}")
            else:
                self.frame.after(0, lambda: self.progress.set(100))
            
            if self.translate.get():
                self._log(f"  模式: {output_mode}")
            
            self.frame.after(0, lambda: self.progress.set(100))
            
        except ImportError as e:
            self._log(f"❌ 缺少依赖: {e}")
            self._log("请运行: pip install faster-whisper translators")
        except Exception as e:
            self._log(f"❌ 失败: {e}")
        finally:
            self._running = False

    def _log(self, msg):
        self.frame.after(0, lambda: (self.log_text.insert(tk.END, msg + "\n"), self.log_text.see(tk.END)))
