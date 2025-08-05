<!-- Language Nav -->
<div align="right">
  <a href="#-features"><strong>English</strong></a> | <a href="#-功能特性"><strong>简体中文</strong></a>
</div>

<!-- Logo and Title -->
<div align="center">
  <img src="tool.png" alt="App Screenshot" width="700"/>
  <h1>Whisper Automatic Subtitle Generator</h1>
  <p>
    A user-friendly desktop tool based on PyQt6 and whisper.cpp for generating SRT subtitles from video/audio files with one click.
  </p>
</div>

---

## ✨ Features

- **One-Click Operation**: Generate subtitles from video files in three simple steps.
- **Multi-language UI**: Switch between English and Chinese interfaces on the fly. Easily extendable to other languages.
- **Highly Configurable**:
    - Supports any GGUF/.bin format model from `whisper.cpp`.
    - Adjustable **Temperature** parameter to effectively fix repetitive or unnatural text.
    - Option to **keep the intermediate WAV file** for debugging or other purposes.
- **User-Friendly**:
    - Automatically saves the last used directories and settings.
    - Built-in shortcut to the official model download page.
- **Cross-Platform Potential**: Built with Python and PyQt, making it easy to adapt for other operating systems.

## 🚀 How to Use (For End-Users)

1.  Go to the [**Releases Page**](https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME/releases) of this project.
2.  Download the latest `.zip` package (e.g., `WhisperTool-v1.0-Windows.zip`).
3.  Unzip the package to any folder.
4.  **Important**: Place your downloaded `whisper.cpp` model files (e.g., `ggml-large-v3.bin`) into the same folder as `WhisperTool.exe`.
5.  Double-click `WhisperTool.exe` to run the application.

## 🛠️ How to Run from Source (For Developers)

1.  **Clone the repository**
    ```bash
    git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME.git
    cd YOUR_REPOSITORY_NAME
    ```

2.  **Install Python dependencies**
    ```bash
    pip install PyQt6
    ```

3.  **Prepare Core Binaries**
    - Download **FFmpeg** from its official website and place `ffmpeg.exe` in the project root.
    - Download pre-compiled binaries of **whisper.cpp** and place `whisper-cli.exe` and all its required `.dll` files in the project root.

4.  **Run the application**
    ```bash
    python pyqt_gui.py
    ```

## 🙏 Acknowledgements

- **[whisper.cpp](https://github.com/ggerganov/whisper.cpp)** for the powerful C++ inference engine.
- **[FFmpeg](https://ffmpeg.org/)** for robust audio/video processing.
- **[PyQt6](https://www.riverbankcomputing.com/software/pyqt/)** for the GUI framework.

---
<br>

<!--
======================================================================================================
CHINESE DOCUMENTATION / 中文文档
======================================================================================================
-->

<!-- Logo and Title -->
<div align="center">
  <img src="tool.png" alt="程序截图" width="700"/>
  <h1>Whisper 全自动字幕生成工具</h1>
  <p>
    一款基于 PyQt6 和 whisper.cpp 的图形化桌面工具，可以方便地为视频/音频文件一键生成 SRT 字幕。
  </p>
</div>

---

## ✨ 功能特性

- **一键操作**: 简单三步即可从视频文件中提取音频并生成字幕。
- **多语言界面**: 支持中/英文界面动态切换，并可轻松扩展。
- **高度可配置**:
    - 支持任意 `whisper.cpp` GGUF/.bin 格式的模型。
    - 可调 **Temperature** 参数，有效解决字幕重复或过于死板的问题。
    - 可选 **保留中间WAV文件**，方便二次处理或调试。
- **用户友好**:
    - 自动保存上次使用的目录和配置，方便下次使用。
    - 内置官方模型下载页面的快捷链接。
- **跨平台潜力**: 基于 Python 和 PyQt 构建，易于适配其他操作系统。

## 🚀 如何使用 (普通用户)

1.  访问本项目的 [**Releases 页面**](https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME/releases)。
2.  下载最新的 `.zip` 压缩包 (例如 `WhisperTool-v1.0-Windows.zip`)。
3.  将压缩包解压到任意位置。
4.  **重要**: 将你下载的 `whisper.cpp` 模型文件 (例如 `ggml-large-v3.bin`) 放到与 `WhisperTool.exe` 相同的文件夹里。
5.  双击 `WhisperTool.exe` 启动程序。

## 🛠️ 如何从源码运行 (开发者)

1.  **克隆仓库**
    ```bash
    git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME.git
    cd YOUR_REPOSITORY_NAME
    ```

2.  **安装Python依赖**
    ```bash
    pip install PyQt6
    ```

3.  **准备核心程序**
    - 从官网下载 **FFmpeg** 并将其 `ffmpeg.exe` 放入项目根目录。
    - 从官网下载 **whisper.cpp** 的预编译程序，并将其 `whisper-cli.exe` 和所有必需的 `.dll` 文件放入项目根目录。

4.  **运行程序**
    ```bash
    python pyqt_gui.py
    ```

## 🙏 致谢

- **[whisper.cpp](https://github.com/ggerganov/whisper.cpp)** 提供了强大的 C++ 推理引擎。
- **[FFmpeg](https://ffmpeg.org/)** 提供了稳健的音视频处理能力。
- **[PyQt6](https://www.riverbankcomputing.com/software/pyqt/)** 提供了图形界面框架。