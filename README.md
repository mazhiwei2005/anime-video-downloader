# 🎬 稀饭视频工具箱 Pro

> 一站式动漫视频处理工具，支持下载、字幕、翻译、画中画、视频处理等功能

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)

## ✨ 功能特性

### 📥 视频下载
- **稀饭动漫下载** - 支持批量下载动漫视频
- **多线路支持** - 自动选择最佳下载线路
- **断点续传** - 支持暂停和继续下载
- **自动命名** - 按集数自动命名文件

### 📝 AI 字幕处理
- **语音识别** - 基于 Whisper 的语音转文字
- **AI 翻译** - 支持 Qwen2.5、Sakura 翻译引擎
- **字幕校对** - AI 自动校对字幕准确性
- **字幕烧录** - 将字幕硬编码到视频中

### 🖼️ 画中画处理
- **多画面合成** - 支持左、中、右三区域布局
- **背景视频** - 可添加风景视频作为背景
- **截图叠加** - 支持叠加图片作为画中画
- **批量处理** - 支持文件夹批量导入

### 🎥 视频处理
- **视频合并** - 多个视频无缝合并
- **视频分割** - 按时间或集数分割视频
- **格式转换** - 支持多种视频格式互转
- **视频压缩** - 智能压缩视频大小
- **帧提取** - 从视频中提取关键帧

### 🤖 AI 功能
- **AI 水印去除** - 智能去除视频水印
- **AI 封面生成** - 自动生成视频封面
- **AI 字幕生成** - 自动生成字幕文件

## 🚀 快速开始

### 环境要求
- Python 3.10+
- FFmpeg
- CUDA（可选，用于 GPU 加速）

### 安装步骤

1. **克隆仓库**
```bash
git clone https://github.com/mazhiwei2005/anime-video-downloader.git
cd anime-video-downloader
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置 FFmpeg**
```bash
# 下载 FFmpeg 并添加到 PATH
# 或者将 ffmpeg.exe 放在程序目录下
```

4. **运行程序**
```bash
python main.py
```

## 📁 项目结构

```
稀饭视频工具箱Pro/
├── main.py                 # 主程序入口
├── config.json            # 配置文件
├── requirements.txt       # 依赖列表
├── pages/                 # 功能页面
│   ├── dashboard.py      # 仪表盘
│   ├── video_download.py # 视频下载
│   ├── ai_subtitle.py    # AI字幕
│   ├── pip.py            # 画中画
│   ├── video_merge.py    # 视频合并
│   ├── video_split.py    # 视频分割
│   ├── format_convert.py # 格式转换
│   ├── video_compress.py # 视频压缩
│   ├── video_frame.py    # 帧提取
│   ├── ai_watermark.py   # AI水印去除
│   ├── ai_cover.py       # AI封面生成
│   ├── video_process.py  # 视频处理
│   ├── settings.py       # 设置页面
│   └── about.py          # 关于页面
└── assets/                # 资源文件
```

## ⚙️ 配置说明

### config.json
```json
{
  "save_dir": "G:\\测试下载",
  "anime_domains": ["dm.xifanacg.com"],
  "active_domain": "dm.xifanacg.com",
  "whisper_model": "base",
  "translate_engine": "qwen2.5",
  "ocr_model": "paddleocr"
}
```

### 翻译引擎配置
- **Qwen2.5** - 本地 Ollama 部署，免费使用
- **Sakura** - 专业日语翻译模型
- **在线 API** - 支持 OpenAI 兼容接口

## 🎯 使用场景

### 场景 1：批量下载动漫
1. 打开"视频下载"页面
2. 粘贴稀饭动漫链接
3. 选择保存目录
4. 点击"开始下载"

### 场景 2：添加字幕
1. 打开"AI字幕"页面
2. 导入视频文件
3. 选择语音识别模型
4. 选择翻译引擎
5. 点击"生成字幕"

### 场景 3：画中画合成
1. 打开"画中画"页面
2. 导入主视频和背景视频
3. 调整布局和位置
4. 点击"开始处理"

## 🔧 高级功能

### GPU 加速
- 支持 NVIDIA NVENC 硬件编码
- 自动检测 GPU 并切换编码器
- 编码速度提升 5-10 倍

### 批量处理
- 支持文件夹批量导入
- 自动检测视频文件
- 批量处理并输出

### 定时任务
- 支持定时下载
- 支持定时处理
- 支持任务队列

## 📊 性能优化

### 编码优化
- 使用 NVENC 硬件编码
- 智能选择编码参数
- 平衡质量和速度

### 内存优化
- 流式处理大文件
- 分段处理超长视频
- 自动释放内存

## 🐛 常见问题

### Q: 下载速度慢怎么办？
A: 尝试切换下载线路，或检查网络连接。

### Q: 字幕识别不准确？
A: 尝试使用更大的 Whisper 模型（medium 或 large）。

### Q: 视频处理失败？
A: 检查 FFmpeg 是否正确安装，查看错误日志。

### Q: GPU 加速无效？
A: 确保安装了 NVIDIA 驱动和 CUDA toolkit。

## 📝 更新日志

### v2.0 (2025-06-01)
- 新增 AI 水印去除功能
- 新增 AI 封面生成功能
- 优化画中画处理速度
- 修复字幕烧录问题

### v1.5 (2025-05-15)
- 新增批量下载功能
- 新增多线路支持
- 优化下载稳定性

### v1.0 (2025-05-01)
- 初始版本发布
- 支持基础视频下载
- 支持字幕处理

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙏 致谢

- [FFmpeg](https://ffmpeg.org/) - 视频处理框架
- [Whisper](https://github.com/openai/whisper) - 语音识别模型
- [Qwen2.5](https://github.com/QwenLM/Qwen2.5) - 翻译模型
- [ttkbootstrap](https://github.com/israel-dryer/ttkbootstrap) - GUI 框架

## 📞 联系方式

- GitHub: [@mazhiwei2005](https://github.com/mazhiwei2005)
- Email: 359923331@qq.com

---

⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！
