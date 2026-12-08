"""Dialogs & frontend index routes."""

import os
from flask import Blueprint, jsonify, render_template, request

from gsm.config import APP_NAME, APP_VERSION

dialogs_bp = Blueprint("dialogs", __name__)


@dialogs_bp.route("/")
def index():
    return render_template("index.html", app_name=APP_NAME, app_version=APP_VERSION)


@dialogs_bp.route("/api/dialogs/select-folder", methods=["POST"])
def api_select_folder():
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        folder = filedialog.askdirectory(title="Chọn thư mục dự án")
        root.destroy()
        if folder:
            return jsonify({"path": folder})
        return jsonify({"path": "", "cancelled": True})
    except ImportError:
        return jsonify({"error": "tkinter not available", "path": ""})


@dialogs_bp.route("/api/browse-file", methods=["POST"])
def api_browse_file():
    """Mở hộp thoại chọn file trên Windows."""
    data = request.get_json(silent=True) or {}
    file_type = data.get("type", "any")
    title = "Chọn file"
    filetypes = [("Tất cả file", "*.*")]
    if file_type == "apk":
        title = "Chọn file Android APK"
        filetypes = [("Android Package", "*.apk"), ("Tất cả", "*.*")]
    elif file_type == "bin":
        title = "Chọn file Firmware ESP32 (.bin)"
        filetypes = [("Firmware Binary", "*.bin"), ("Tất cả", "*.*")]
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        filepath = filedialog.askopenfilename(title=title, filetypes=filetypes)
        root.destroy()
        if filepath:
            return jsonify({"path": os.path.normpath(filepath)})
        return jsonify({"path": "", "cancelled": True})
    except Exception as e:
        return jsonify({"error": str(e), "path": ""})
