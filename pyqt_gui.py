# -*- coding: utf-8 -*-
# 文件名: whisper_gui_v1.6.py (多语言支持) - 最终修复版

import sys
import os
import subprocess
import json
import webbrowser

from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QFileDialog, QLabel, QTextEdit, QMessageBox, QFrame,
                             QCheckBox, QDoubleSpinBox, QComboBox)
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QIcon


# --- 全局配置 ---
def get_resource_path():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.abspath(__file__))


def get_executable_directory():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


RESOURCE_PATH = get_resource_path()
EXECUTABLE_DIR = get_executable_directory()
FFMPEG_EXE = os.path.join(RESOURCE_PATH, "ffmpeg.exe")
WHISPER_EXE = os.path.join(RESOURCE_PATH, "whisper-cli.exe")
CONFIG_FILE = os.path.join(EXECUTABLE_DIR, "config.json")
TRANSLATIONS_FILE = os.path.join(RESOURCE_PATH, "translations.json")


# --- 翻译管理器 ---
class Translator:
    def __init__(self):
        self.translations = {}
        self.language = "en"  # 默认语言
        try:
            with open(TRANSLATIONS_FILE, 'r', encoding='utf-8') as f:
                self.translations = json.load(f)
        except Exception as e:
            # 在GUI完全加载前显示错误
            app_temp = QApplication.instance() or QApplication(sys.argv)
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Icon.Critical)
            msg_box.setText(
                f"错误: `translations.json` 未找到或已损坏。\nError: `translations.json` not found or corrupted.\n\n{e}")
            msg_box.setInformativeText(
                "程序无法在没有翻译文件的情况下启动。\nThe application cannot start without the translation file.")
            msg_box.setWindowTitle("致命错误 / Fatal Error")
            msg_box.exec()
            sys.exit(1)

    def set_language(self, lang_code):
        if lang_code in self.translations:
            self.language = lang_code

    def get_available_languages(self):
        return list(self.translations.keys())

    def tr(self, key, **kwargs):
        try:
            text = self.translations[self.language].get(key, f"<{key}>")
            return text.format(**kwargs)
        except KeyError:
            # 如果语言不存在，回退到英语
            text = self.translations["en"].get(key, f"<{key}>")
            return text.format(**kwargs)
        except Exception:
            return f"<translation error: {key}>"


# --- 工作线程 ---
class Worker(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(str, bool)

    def __init__(self, video_path, model_path, temperature, keep_audio, all_translations, language):
        super().__init__()
        self.video_path = video_path
        self.model_path = model_path
        self.temperature = temperature
        self.keep_audio = keep_audio
        self.translations = all_translations
        self.language = language
        self.is_running = True

    def tr(self, key, **kwargs):
        """Worker线程内部使用的健壮的翻译函数"""
        # 步骤1: 安全地获取翻译模板字符串，优先当前语言，然后回退到英语
        lang_dict = self.translations.get(self.language, self.translations.get("en", {}))
        text_template = lang_dict.get(key)

        # 如果当前语言没有这个key，则直接从英语中获取
        if text_template is None:
            text_template = self.translations.get("en", {}).get(key, f"<{key}>")

        # 步骤2: 安全地格式化字符串
        try:
            return text_template.format(**kwargs)
        except (KeyError, ValueError) as e:
            # 如果格式化失败 (比如占位符和参数不匹配), 返回一个明确的错误信息而不是崩溃
            return f"<translation format error for key '{key}': {e}>"

    def run(self):
        temp_audio_path = ""
        try:
            if not os.path.exists(FFMPEG_EXE):
                raise FileNotFoundError(self.tr("worker_error_ffmpeg_not_found"))
            if not os.path.exists(WHISPER_EXE):
                raise FileNotFoundError(self.tr("worker_error_whisper_not_found"))

            self.progress.emit(self.tr("worker_step1"))
            video_dir = os.path.dirname(self.video_path)
            video_basename = os.path.splitext(os.path.basename(self.video_path))[0]
            temp_audio_path = os.path.join(video_dir, f"{video_basename}_temp_audio.wav")

            ffmpeg_command = [FFMPEG_EXE, '-i', self.video_path, '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', '-y',
                              temp_audio_path]
            subprocess.run(ffmpeg_command, check=True, capture_output=True, text=True, encoding='utf-8',
                           errors='ignore', creationflags=subprocess.CREATE_NO_WINDOW)

            if not os.path.exists(temp_audio_path):
                raise FileNotFoundError(self.tr("worker_error_wav_not_created"))

            self.progress.emit(self.tr("worker_step1_success"))
            self.progress.emit(self.tr("worker_step2"))

            self.progress.emit(self.tr("worker_model_info", model_name=os.path.basename(self.model_path)))
            self.progress.emit(self.tr("worker_temp_info", temperature=self.temperature))
            self.progress.emit(self.tr("worker_wait_prompt"))

            whisper_command = [WHISPER_EXE, '-m', self.model_path, '-f', temp_audio_path, '--temperature',
                               str(self.temperature), '-osrt']
            process = subprocess.Popen(whisper_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       encoding='utf-8', errors='ignore', creationflags=subprocess.CREATE_NO_WINDOW)

            while self.is_running:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    self.progress.emit(output.strip())

            if not self.is_running:
                process.terminate()
                self.progress.emit(self.tr("worker_user_stopped"))
                self.cleanup(temp_audio_path)
                return

            self.progress.emit(self.tr("worker_step3"))
            srt_generated_path = temp_audio_path + '.srt'
            final_srt_path = os.path.join(video_dir, f"{video_basename}.srt")

            if os.path.exists(srt_generated_path):
                if os.path.exists(final_srt_path): os.remove(final_srt_path)
                os.rename(srt_generated_path, final_srt_path)

                self.finished.emit(self.tr("worker_task_success", srt_path=final_srt_path), True)
            else:
                raise FileNotFoundError(self.tr("worker_error_srt_not_found"))

        except Exception as e:
            self.finished.emit(self.tr("worker_generic_error", error=str(e)), False)
        finally:
            if not self.keep_audio:
                self.cleanup(temp_audio_path)
            else:
                if temp_audio_path and os.path.exists(temp_audio_path):
                    self.progress.emit(self.tr("worker_audio_kept", audio_path=temp_audio_path))

    def cleanup(self, path):
        if path and os.path.exists(path):
            try:
                os.remove(path)
                self.progress.emit(self.tr("worker_temp_file_deleted", filename=os.path.basename(path)))
            except Exception as e:
                self.progress.emit(self.tr("worker_temp_file_delete_fail", error=e))

    def stop(self):
        self.is_running = False


# --- 配置文件读写函数 ---
def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}


def save_config(data):
    current_config = load_config()
    current_config.update(data)
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(current_config, f, indent=4)


# --- 主窗口界面 ---
class App(QWidget):
    def __init__(self, translator):
        super().__init__()

        self.translator = translator

        self.setGeometry(200, 200, 800, 700)
        icon_path = os.path.join(EXECUTABLE_DIR, 'icon.ico')
        if os.path.exists(icon_path): self.setWindowIcon(QIcon(icon_path))

        self.video_path = ""
        self.model_path = ""
        self.worker_thread = None

        main_layout = QVBoxLayout(self)

        # --- 语言选择区域 ---
        lang_layout = QHBoxLayout()
        lang_layout.addStretch()
        self.lang_combo = QComboBox()
        lang_map = {"en": "English", "zh": "简体中文"}
        for code, name in lang_map.items():
            if code in self.translator.get_available_languages():
                self.lang_combo.addItem(name, code)
        lang_layout.addWidget(self.lang_combo)
        main_layout.addLayout(lang_layout)

        # --- 选择文件区域 ---
        selection_frame = QFrame(self)
        selection_layout = QVBoxLayout(selection_frame)
        selection_frame.setFrameShape(QFrame.Shape.StyledPanel)

        video_layout = QHBoxLayout()
        self.btn_select_video = QPushButton()
        self.btn_select_video.setMinimumHeight(35)
        self.video_label = QLabel()
        self.video_label.setStyleSheet("color: #555;")
        video_layout.addWidget(self.btn_select_video)
        video_layout.addWidget(self.video_label, 1)
        selection_layout.addLayout(video_layout)

        model_layout = QHBoxLayout()
        self.btn_select_model = QPushButton()
        self.btn_select_model.setMinimumHeight(35)
        self.model_label = QLabel()
        self.model_label.setStyleSheet("color: #555;")
        self.btn_download_model = QPushButton()
        self.btn_download_model.setMinimumHeight(35)
        model_layout.addWidget(self.btn_select_model)
        model_layout.addWidget(self.model_label, 1)
        model_layout.addWidget(self.btn_download_model)
        selection_layout.addLayout(model_layout)
        main_layout.addWidget(selection_frame)

        # --- 高级参数设置区域 ---
        options_frame = QFrame(self)
        options_layout = QHBoxLayout(options_frame)
        options_frame.setFrameShape(QFrame.Shape.StyledPanel)

        self.temp_label = QLabel()
        self.temp_input = QDoubleSpinBox()
        self.temp_input.setRange(0.0, 1.0)
        self.temp_input.setSingleStep(0.1)
        self.temp_input.setValue(0.4)

        self.keep_audio_checkbox = QCheckBox()

        options_layout.addWidget(self.temp_label)
        options_layout.addWidget(self.temp_input)
        options_layout.addStretch(1)
        options_layout.addWidget(self.keep_audio_checkbox)
        main_layout.addWidget(options_frame)

        # --- 开始按钮和日志 ---
        self.btn_start = QPushButton()
        self.btn_start.setMinimumHeight(45)
        self.btn_start.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: white; background-color: #007BFF; border-radius: 5px;")

        self.status_box = QTextEdit(self)
        self.status_box.setReadOnly(True)

        self.log_label = QLabel()
        main_layout.addWidget(self.btn_start)
        main_layout.addWidget(self.log_label)
        main_layout.addWidget(self.status_box, 1)

        # --- 信号连接 ---
        self.lang_combo.currentTextChanged.connect(self.change_language)
        self.btn_select_video.clicked.connect(self.select_video)
        self.btn_select_model.clicked.connect(self.select_model)
        self.btn_start.clicked.connect(self.start_processing)
        self.btn_download_model.clicked.connect(self.open_model_download_page)

        # --- 初始化 ---
        self.load_settings()
        self.retranslate_ui()

    def retranslate_ui(self):
        tr = self.translator.tr
        self.setWindowTitle(tr("window_title"))
        self.btn_select_video.setText(tr("select_video_btn"))
        if not self.video_path: self.video_label.setText(tr("video_label_initial"))
        self.btn_select_model.setText(tr("select_model_btn"))
        if not self.model_path: self.model_label.setText(tr("model_label_initial"))
        self.btn_download_model.setText(tr("download_models_btn"))
        self.temp_label.setText(tr("temp_label"))
        self.temp_input.setToolTip(tr("temp_tooltip"))
        self.keep_audio_checkbox.setText(tr("keep_audio_checkbox"))
        self.keep_audio_checkbox.setToolTip(tr("keep_audio_tooltip"))
        self.btn_start.setText(tr("start_btn"))
        self.log_label.setText(tr("log_label"))
        if self.video_path: self.video_label.setText(
            tr("video_label_selected", filename=os.path.basename(self.video_path)))
        # 模型标签的文本在 load_settings 中根据不同情况（默认/上次使用）设置

    def change_language(self):
        lang_code = self.lang_combo.currentData()
        if lang_code and lang_code != self.translator.language:
            self.translator.set_language(lang_code)
            self.retranslate_ui()
            save_config({'last_language': lang_code})
            self.status_box.setText(self.translator.tr("welcome_message"))
            # 重新加载模型标签文本以匹配新语言
            self.update_model_label_text()

    def select_video(self):
        config = load_config()
        last_dir = config.get('last_video_dir', '')
        path, _ = QFileDialog.getOpenFileName(self, self.translator.tr("select_video_dialog_title"), last_dir,
                                              "视频文件 (*.mp4 *.mkv *.avi *.mov *.webm *.flv)")
        if path:
            self.video_path = path
            self.video_label.setText(self.translator.tr("video_label_selected", filename=os.path.basename(path)))
            self.video_label.setStyleSheet("color: #006400;")

    def select_model(self):
        config = load_config()
        last_dir = os.path.dirname(config.get('last_model_path', EXECUTABLE_DIR))
        path, _ = QFileDialog.getOpenFileName(self, self.translator.tr("select_model_dialog_title"), last_dir,
                                              "模型文件 (*.bin)")
        if path:
            self.model_path = path
            self.model_label.setText(self.translator.tr("model_label_selected", filename=os.path.basename(path)))
            self.model_label.setStyleSheet("color: #006400;")
            self.is_last_used_model = False  # 标记为用户手动选择

    def open_model_download_page(self):
        url = "https://huggingface.co/ggerganov/whisper.cpp/tree/main"
        webbrowser.open(url)
        self.status_box.append(self.translator.tr("model_download_page_opened", url=url))

    def load_settings(self):
        config = load_config()

        last_lang = config.get('last_language', 'zh')  # 默认中文
        self.translator.set_language(last_lang)
        index = self.lang_combo.findData(last_lang)
        if index != -1:
            self.lang_combo.setCurrentIndex(index)

        last_temp = config.get('last_temperature', 0.4)
        last_keep_audio = config.get('last_keep_audio', False)
        self.temp_input.setValue(last_temp)
        self.keep_audio_checkbox.setChecked(last_keep_audio)

        self.status_box.setText(self.translator.tr("welcome_message"))
        self.update_model_label_text(is_initial_load=True)

    def update_model_label_text(self, is_initial_load=False):
        tr = self.translator.tr
        config = load_config()

        # 仅在初次加载时检查上次使用的模型
        if is_initial_load:
            last_model_path = config.get('last_model_path')
            if last_model_path and os.path.exists(last_model_path):
                self.model_path = last_model_path
                self.model_label.setText(tr("model_label_loaded_last", filename=os.path.basename(last_model_path)))
                self.model_label.setStyleSheet("color: #006400;")
                self.status_box.append(tr("config_loaded_success"))
                return

        # 如果没有上次使用的模型，或者不是初次加载（例如切换语言），则检查默认模型
        found_models = [f for f in os.listdir(EXECUTABLE_DIR) if f.endswith('.bin')]
        if not self.model_path and not found_models:
            self.model_label.setText(tr("model_label_initial"))
            self.model_label.setStyleSheet("color: #555;")
            if is_initial_load: self.status_box.append(tr("model_not_found_prompt"))
            return

        if not self.model_path:  # 如果当前没有模型路径，则加载默认
            default_model_name = 'ggml-large-v3-q5_0.bin'
            if default_model_name in found_models:
                model_to_load = default_model_name
            else:
                model_to_load = found_models[0]
                if is_initial_load: self.status_box.append(
                    tr("default_model_fallback", default_model=default_model_name, found_model=model_to_load))
            self.model_path = os.path.join(EXECUTABLE_DIR, model_to_load)
            self.model_label.setText(tr("model_label_loaded_default", filename=os.path.basename(self.model_path)))
            self.model_label.setStyleSheet("color: #006400;")

    def start_processing(self):
        tr = self.translator.tr
        if not self.video_path or not self.model_path:
            QMessageBox.warning(self, tr("warning_title"), tr("warning_select_files"))
            return

        temperature = self.temp_input.value()
        keep_audio = self.keep_audio_checkbox.isChecked()

        self.btn_start.setEnabled(False)
        self.btn_start.setText(tr("start_btn_running"))
        self.status_box.clear()

        # 直接传递整个翻译字典和当前语言代码，更稳定
        all_translations = self.translator.translations
        current_language = self.translator.language
        self.worker_thread = Worker(self.video_path, self.model_path, temperature, keep_audio,
                                    all_translations, current_language)

        self.worker_thread.progress.connect(self.update_status)
        self.worker_thread.finished.connect(self.on_finished)
        self.worker_thread.start()

    def update_status(self, message):
        self.status_box.append(message)
        self.status_box.verticalScrollBar().setValue(self.status_box.verticalScrollBar().maximum())

    def on_finished(self, message, success):
        tr = self.translator.tr
        self.btn_start.setEnabled(True)
        self.btn_start.setText(tr("start_btn"))

        if success:
            save_config({
                'last_video_dir': os.path.dirname(self.video_path),
                'last_model_path': self.model_path,
                'last_temperature': self.temp_input.value(),
                'last_keep_audio': self.keep_audio_checkbox.isChecked(),
                'last_language': self.translator.language
            })

        self.status_box.append(tr("task_finished_banner"))
        if success:
            QMessageBox.information(self, tr("finish_title_success"), message)
        else:
            QMessageBox.critical(self, tr("finish_title_fail"), message)

        self.worker_thread = None

    def closeEvent(self, event):
        tr = self.translator.tr
        if self.worker_thread and self.worker_thread.isRunning():
            reply = QMessageBox.question(self, tr("confirm_exit_title"), tr("confirm_exit_text"),
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.worker_thread.stop()
                self.worker_thread.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    translator = Translator()  # 先创建翻译器实例
    ex = App(translator)  # 将实例传递给主窗口
    ex.show()
    sys.exit(app.exec())
