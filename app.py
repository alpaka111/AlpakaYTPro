#!/usr/bin/env python3
import json
import os
import queue
import subprocess
import sys
import threading
import urllib.request
import webbrowser
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from yt_dlp import YoutubeDL

APP_VERSION = "1.0.1"
APP_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_PATH = os.path.join(APP_DIR, "download_history.json")
QUEUE_PATH = os.path.join(APP_DIR, "download_queue.json")


@dataclass
class DownloadItem:
    url: str
    title: str
    status: str = "waiting"

    def to_dict(self) -> dict:
        return {"url": self.url, "title": self.title, "status": self.status}


class YouTubeDownloaderApp:
    RESOLUTION_RULES = {
        "Best": "bestvideo*+bestaudio/best",
        "2160p (4K)": "bestvideo*[height<=2160]+bestaudio/best[height<=2160]",
        "1440p": "bestvideo*[height<=1440]+bestaudio/best[height<=1440]",
        "1080p": "bestvideo*[height<=1080]+bestaudio/best[height<=1080]",
        "720p": "bestvideo*[height<=720]+bestaudio/best[height<=720]",
        "480p": "bestvideo*[height<=480]+bestaudio/best[height<=480]",
    }
    AUDIO_BITRATES = ["128", "192", "256", "320"]

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self._apply_window_scaling()
        self.root.title("Alpaka Inc - YouTube Downloader Pro")
        self.root.geometry("1120x720")
        self.root.minsize(980, 660)
        self.root.configure(bg="#16181d")

        self.status_var = tk.StringVar(value="Ready to download")
        self.progress_var = tk.DoubleVar(value=0.0)
        self.download_dir_var = tk.StringVar(value=os.path.expanduser("~/Downloads"))
        self.url_var = tk.StringVar()
        self.format_var = tk.StringVar(value="mp4")
        self.resolution_var = tk.StringVar(value="Best")
        self.playlist_var = tk.BooleanVar(value=False)
        self.subtitle_var = tk.BooleanVar(value=False)
        self.thumb_var = tk.BooleanVar(value=False)
        self.audio_bitrate_var = tk.StringVar(value="320")
        self.audio_codec_var = tk.StringVar(value="mp3")
        self.queue_summary_var = tk.StringVar(value="Queue: 0 items")
        self.history_summary_var = tk.StringVar(value="History: 0 entries")
        self.folder_summary_var = tk.StringVar(value=self.download_dir_var.get())
        self.output_summary_var = tk.StringVar(value="")

        self.event_queue: queue.Queue = queue.Queue()
        self.downloading = False
        self.queue_items: list[DownloadItem] = []
        self.cancel_requested = False
        self.compact_layout = False

        self._configure_styles()
        self._build_ui()
        self._load_queue()
        self.root.after(2000, self.check_update)
        self._load_history_view()
        self._refresh_output_summary()
        self._refresh_queue_view()
        self.root.bind("<Configure>", self._handle_window_resize)
        self.format_var.trace_add("write", self._on_output_option_change)
        self.resolution_var.trace_add("write", self._on_output_option_change)
        self.audio_bitrate_var.trace_add("write", self._on_output_option_change)
        self.audio_codec_var.trace_add("write", self._on_output_option_change)
        self.root.after(120, self._process_events)

    def _apply_window_scaling(self) -> None:
        try:
            current = float(self.root.tk.call("tk", "scaling"))
        except tk.TclError:
            current = 1.0
        try:
            pixels_per_inch = self.root.winfo_fpixels("1i")
        except tk.TclError:
            pixels_per_inch = 96.0
        target = max(current, pixels_per_inch / 72.0)
        self.root.tk.call("tk", "scaling", target)

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#16181d")
        style.configure("Surface.TFrame", background="#20242c")
        style.configure("Card.TLabelframe", background="#1d2128", borderwidth=0, relief="flat")
        style.configure("Card.TLabelframe.Label", background="#1d2128", foreground="#f3f4f6", font=("Helvetica", 11, "bold"))
        style.configure("Brand.TLabel", font=("Helvetica", 22, "bold"), foreground="#f9fafb", background="#16181d")
        style.configure("SubBrand.TLabel", font=("Helvetica", 10), foreground="#97a0ad", background="#16181d")
        style.configure("SectionTitle.TLabel", font=("Helvetica", 10, "bold"), foreground="#f3f4f6", background="#1d2128")
        style.configure("Meta.TLabel", font=("Helvetica", 9), foreground="#97a0ad", background="#1d2128")
        style.configure("Primary.TButton", font=("Helvetica", 10, "bold"), padding=(12, 10), background="#3b82f6", foreground="#ffffff", borderwidth=0)
        style.map("Primary.TButton", background=[("active", "#2563eb")])
        style.configure("Secondary.TButton", padding=(10, 9), background="#2a2f39", foreground="#e5e7eb", borderwidth=0)
        style.map("Secondary.TButton", background=[("active", "#363d49")])
        style.configure("Status.TLabel", font=("Helvetica", 10), foreground="#d1d5db", background="#16181d")
        style.configure("TCheckbutton", background="#1d2128", foreground="#d1d5db")
        style.configure("TLabel", background="#1d2128", foreground="#d1d5db")
        style.configure("TFrame", background="#1d2128")
        style.configure("TEntry", padding=7, fieldbackground="#252a33", foreground="#f3f4f6", borderwidth=1)
        style.configure("TCombobox", padding=5, fieldbackground="#252a33", foreground="#616161", borderwidth=1)
        style.configure("Thin.Horizontal.TProgressbar", troughcolor="#2a2f39", background="#3b82f6", borderwidth=0, thickness=6)

    def _build_ui(self) -> None:
        self.outer = ttk.Frame(self.root, padding=18, style="App.TFrame")
        outer = self.outer
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=2)
        outer.columnconfigure(1, weight=3)
        outer.rowconfigure(2, weight=1)
        outer.rowconfigure(3, weight=0)

        header = ttk.Frame(outer, style="App.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Alpaka Inc", style="Brand.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="YouTube Downloader Pro", style="SubBrand.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Label(
            header,
            text="A modern downloader with queue management, history, and simple audio or video export.",
            style="SubBrand.TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))

        self.stats = ttk.Frame(outer, style="App.TFrame")
        stats = self.stats
        stats.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        stats.columnconfigure(0, weight=2)
        stats.columnconfigure(1, weight=1)
        stats.columnconfigure(2, weight=1)
        self.stat_cards = [
            self._build_stat_card(stats, 0, "Output folder", self.folder_summary_var),
            self._build_stat_card(stats, 1, "Queue", self.queue_summary_var),
            self._build_stat_card(stats, 2, "History", self.history_summary_var),
        ]

        self.left = ttk.LabelFrame(outer, text="New Download", padding=14, style="Card.TLabelframe")
        left = self.left
        left.grid(row=2, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        left.columnconfigure(0, weight=1)

        ttk.Label(left, text="Video or playlist URL", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        self.url_entry = ttk.Entry(left, textvariable=self.url_var)
        self.url_entry.grid(row=1, column=0, sticky="ew", pady=(4, 8))

        folder_row = ttk.Frame(left)
        folder_row.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        folder_row.columnconfigure(0, weight=1)
        ttk.Entry(folder_row, textvariable=self.download_dir_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(folder_row, text="Browse...", command=self.choose_folder, style="Secondary.TButton").grid(row=0, column=1, padx=(8, 0))

        quality_card = ttk.Frame(left, padding=12, style="Surface.TFrame")
        quality_card.grid(row=3, column=0, sticky="ew", pady=(6, 8))
        quality_card.columnconfigure(0, weight=1)
        ttk.Label(quality_card, text="Quality and Format", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))

        opts_grid = ttk.Frame(quality_card)
        opts_grid.grid(row=1, column=0, sticky="ew")
        opts_grid.columnconfigure(1, weight=1)
        opts_grid.columnconfigure(3, weight=1)
        opts_grid.columnconfigure(5, weight=1)

        ttk.Label(opts_grid, text="Format").grid(row=0, column=0, sticky="w")
        self.format_box = ttk.Combobox(
            opts_grid,
            textvariable=self.format_var,
            values=["mp4", "mkv", "webm", "mp3", "wav"],
            state="readonly",
            width=9,
        )
        self.format_box.grid(row=0, column=1, sticky="ew", padx=(5, 10))
        ttk.Label(opts_grid, text="Resolution").grid(row=0, column=2, sticky="w")
        self.resolution_box = ttk.Combobox(
            opts_grid,
            textvariable=self.resolution_var,
            values=list(self.RESOLUTION_RULES.keys()),
            state="readonly",
            width=20,
        )
        self.resolution_box.grid(row=0, column=3, sticky="ew", padx=(5, 10))
        ttk.Label(opts_grid, text="Audio bitrate").grid(row=0, column=4, sticky="w")
        self.bitrate_box = ttk.Combobox(
            opts_grid,
            textvariable=self.audio_bitrate_var,
            values=self.AUDIO_BITRATES,
            state="readonly",
            width=6,
        )
        self.bitrate_box.grid(row=0, column=5, sticky="ew", padx=(5, 0))
        ttk.Label(quality_card, textvariable=self.output_summary_var, style="Meta.TLabel").grid(row=2, column=0, sticky="w", pady=(8, 0))

        extras_card = ttk.Frame(left, padding=12, style="Surface.TFrame")
        extras_card.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        extras_card.columnconfigure(0, weight=1)
        ttk.Label(extras_card, text="Extra Options", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))

        audio_opts = ttk.Frame(extras_card)
        audio_opts.grid(row=1, column=0, sticky="w")
        ttk.Label(audio_opts, text="Audio codec").pack(side="left")
        self.codec_box = ttk.Combobox(
            audio_opts,
            textvariable=self.audio_codec_var,
            values=["mp3", "wav"],
            state="readonly",
            width=8,
        )
        self.codec_box.pack(side="left", padx=(8, 20))
        ttk.Checkbutton(audio_opts, text="Download subtitles", variable=self.subtitle_var).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(audio_opts, text="Download thumbnail", variable=self.thumb_var).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(audio_opts, text="Treat as playlist", variable=self.playlist_var).pack(side="left")

        self.controls = ttk.Frame(left)
        controls = self.controls
        controls.grid(row=5, column=0, sticky="ew", pady=(4, 0))
        controls.columnconfigure((0, 1, 2), weight=1)
        self.paste_button = ttk.Button(controls, text="Paste from clipboard", command=self.paste_clipboard, style="Secondary.TButton")
        self.paste_button.grid(row=0, column=0, sticky="ew")
        self.add_button = ttk.Button(controls, text="Add to queue", style="Primary.TButton", command=self.add_to_queue)
        self.add_button.grid(row=0, column=1, sticky="ew", padx=8)
        self.clear_button = ttk.Button(controls, text="Clear field", command=lambda: self.url_var.set(""), style="Secondary.TButton")
        self.clear_button.grid(row=0, column=2, sticky="ew")

        self.right = ttk.LabelFrame(outer, text="Queue", padding=14, style="Card.TLabelframe")
        right = self.right
        right.grid(row=2, column=1, sticky="nsew", pady=(0, 10))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        ttk.Label(right, text="Double-click a queue item to load its URL back into the form.", style="Meta.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        queue_list_frame = ttk.Frame(right)
        queue_list_frame.grid(row=1, column=0, sticky="nsew")
        queue_list_frame.columnconfigure(0, weight=1)
        queue_list_frame.rowconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        self.queue_list = tk.Listbox(
            queue_list_frame,
            activestyle="none",
            height=11,
            bg="#252a33",
            fg="#e5e7eb",
            selectbackground="#3b82f6",
            selectforeground="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#2f3540",
            bd=0,
        )
        self.queue_list.grid(row=0, column=0, sticky="nsew")
        queue_scroll = ttk.Scrollbar(queue_list_frame, orient="vertical", command=self.queue_list.yview)
        queue_scroll.grid(row=0, column=1, sticky="ns")
        self.queue_list.configure(yscrollcommand=queue_scroll.set)
        self.queue_list.bind("<Double-1>", self.load_selected_to_form)

        self.queue_actions = ttk.Frame(right)
        queue_actions = self.queue_actions
        queue_actions.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        queue_actions.columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        self.download_all_button = ttk.Button(queue_actions, text="Download all", style="Primary.TButton", command=self.start_queue)
        self.download_all_button.grid(row=0, column=0, sticky="ew")
        self.download_selected_button = ttk.Button(queue_actions, text="Download selected", command=self.start_selected, style="Secondary.TButton")
        self.download_selected_button.grid(row=0, column=1, sticky="ew", padx=8)
        self.stop_button = ttk.Button(queue_actions, text="Stop", command=self.stop_download, style="Secondary.TButton")
        self.stop_button.grid(row=0, column=2, sticky="ew")
        self.move_up_button = ttk.Button(queue_actions, text="Move up", command=self.move_selected_up, style="Secondary.TButton")
        self.move_up_button.grid(row=0, column=3, sticky="ew", padx=8)
        self.move_down_button = ttk.Button(queue_actions, text="Move down", command=self.move_selected_down, style="Secondary.TButton")
        self.move_down_button.grid(row=0, column=4, sticky="ew")
        self.remove_button = ttk.Button(queue_actions, text="Remove selected", command=self.remove_selected, style="Secondary.TButton")
        self.remove_button.grid(row=0, column=5, sticky="ew", padx=8)
        self.clear_backlog_button = ttk.Button(queue_actions, text="Clear queue", command=self.clear_queue, style="Secondary.TButton")
        self.clear_backlog_button.grid(row=0, column=6, sticky="ew")

        history_frame = ttk.LabelFrame(right, text="History", padding=10, style="Card.TLabelframe")
        history_frame.grid(row=3, column=0, sticky="nsew", pady=(12, 0))
        history_frame.columnconfigure(0, weight=1)
        history_frame.rowconfigure(0, weight=1)
        self.history_list = tk.Listbox(
            history_frame,
            activestyle="none",
            height=7,
            bg="#252a33",
            fg="#e5e7eb",
            selectbackground="#3b82f6",
            selectforeground="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#2f3540",
            bd=0,
        )
        self.history_list.grid(row=0, column=0, sticky="nsew")
        history_scroll = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_list.yview)
        history_scroll.grid(row=0, column=1, sticky="ns")
        self.history_list.configure(yscrollcommand=history_scroll.set)
        history_actions = ttk.Frame(history_frame)
        history_actions.grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Button(history_actions, text="Clear history", command=self.clear_history, style="Secondary.TButton").pack(side="left")
        ttk.Button(history_actions, text="Open folder", command=self.open_download_folder, style="Secondary.TButton").pack(side="left", padx=(8, 0))

        bottom = ttk.Frame(outer, style="App.TFrame")
        bottom.grid(row=3, column=0, columnspan=2, sticky="ew")
        bottom.columnconfigure(0, weight=1)
        ttk.Progressbar(bottom, variable=self.progress_var, maximum=100, mode="determinate", style="Thin.Horizontal.TProgressbar").grid(row=0, column=0, sticky="ew")
        ttk.Label(bottom, textvariable=self.status_var, style="Status.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))

    def _build_stat_card(self, parent: ttk.Frame, column: int, title: str, value_var: tk.StringVar) -> tk.Frame:
        card = tk.Frame(parent, bg="#1d2128", padx=14, pady=12, highlightthickness=1, highlightbackground="#2a2f39")
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        tk.Label(card, text=title.upper(), font=("Helvetica", 8, "bold"), fg="#006aff", bg="#1d2128").pack(anchor="w")
        tk.Label(card, textvariable=value_var, font=("Helvetica", 10, "bold"), fg="#f3f4f6", bg="#1d2128").pack(anchor="w", pady=(6, 0))
        return card

    def _handle_window_resize(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        compact = event.width < 1100
        if compact != self.compact_layout:
            self.compact_layout = compact
            self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        if self.compact_layout:
            self.outer.columnconfigure(0, weight=1)
            self.outer.columnconfigure(1, weight=0)
            self.left.grid_configure(row=2, column=0, columnspan=2, padx=(0, 0))
            self.right.grid_configure(row=3, column=0, columnspan=2, padx=(0, 0))
            for index, card in enumerate(self.stat_cards):
                card.grid_configure(row=index // 2, column=index % 2, padx=0, pady=(0, 8))
            self.stats.columnconfigure(0, weight=1)
            self.stats.columnconfigure(1, weight=1)
            self.stats.columnconfigure(2, weight=0)

            for i in range(3):
                self.controls.columnconfigure(i, weight=1)
            self.paste_button.grid_configure(row=0, column=0, padx=(0, 6), pady=(0, 6))
            self.add_button.grid_configure(row=0, column=1, padx=(0, 0), pady=(0, 6))
            self.clear_button.grid_configure(row=1, column=0, columnspan=2, padx=0)

            for i in range(5):
                self.queue_actions.columnconfigure(i, weight=1)
            self.download_all_button.grid_configure(row=0, column=0, columnspan=2, padx=(0, 8), pady=(0, 6))
            self.download_selected_button.grid_configure(row=0, column=2, columnspan=3, padx=0, pady=(0, 6))
            self.stop_button.grid_configure(row=1, column=0, padx=0, pady=(0, 6))
            self.move_up_button.grid_configure(row=1, column=1, padx=8, pady=(0, 6))
            self.move_down_button.grid_configure(row=1, column=2, padx=0, pady=(0, 6))
            self.remove_button.grid_configure(row=2, column=0, columnspan=2, padx=(0, 8))
            self.clear_backlog_button.grid_configure(row=2, column=2, columnspan=3, padx=0)
        else:
            self.outer.columnconfigure(0, weight=2)
            self.outer.columnconfigure(1, weight=3)
            self.left.grid_configure(row=2, column=0, columnspan=1, padx=(0, 10))
            self.right.grid_configure(row=2, column=1, columnspan=1, padx=(0, 0))
            for index, card in enumerate(self.stat_cards):
                card.grid_configure(row=0, column=index, padx=(0 if index == 0 else 8, 0), pady=0)
            self.stats.columnconfigure(0, weight=2)
            self.stats.columnconfigure(1, weight=1)
            self.stats.columnconfigure(2, weight=1)

            self.paste_button.grid_configure(row=0, column=0, columnspan=1, padx=0, pady=0)
            self.add_button.grid_configure(row=0, column=1, columnspan=1, padx=8, pady=0)
            self.clear_button.grid_configure(row=0, column=2, columnspan=1, padx=0, pady=0)

            self.download_all_button.grid_configure(row=0, column=0, columnspan=1, padx=0, pady=0)
            self.download_selected_button.grid_configure(row=0, column=1, columnspan=1, padx=8, pady=0)
            self.stop_button.grid_configure(row=0, column=2, columnspan=1, padx=0, pady=0)
            self.move_up_button.grid_configure(row=0, column=3, columnspan=1, padx=8, pady=0)
            self.move_down_button.grid_configure(row=0, column=4, columnspan=1, padx=0, pady=0)
            self.remove_button.grid_configure(row=0, column=5, columnspan=1, padx=8, pady=0)
            self.clear_backlog_button.grid_configure(row=0, column=6, columnspan=1, padx=0, pady=0)

    def _on_output_option_change(self, *_args) -> None:
        self._refresh_output_summary()

    def _refresh_output_summary(self) -> None:
        selected_format = self.format_var.get()
        if selected_format in {"mp3", "wav"}:
            summary = f"Output: audio only ({selected_format.upper()}) | codec: {self.audio_codec_var.get().upper() if selected_format == 'mp3' else 'WAV'} | bitrate: {self.audio_bitrate_var.get()} kbps"
            self.resolution_box.configure(state="disabled")
        else:
            summary = f"Output: video {selected_format.upper()} | max: {self.resolution_var.get()} | audio: best available"
            self.resolution_box.configure(state="readonly")
        self.output_summary_var.set(summary)

    def _save_queue(self) -> None:
        with open(QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump([item.to_dict() for item in self.queue_items], f, indent=2, ensure_ascii=False)

    def _load_queue(self) -> None:
        if not os.path.exists(QUEUE_PATH):
            return
        try:
            with open(QUEUE_PATH, "r", encoding="utf-8") as f:
                rows = json.load(f)
        except Exception:
            return
        loaded_items = []
        for row in rows:
            if isinstance(row, dict) and row.get("url"):
                loaded_items.append(
                    DownloadItem(
                        url=str(row.get("url", "")),
                        title=str(row.get("title", row.get("url", ""))),
                        status=str(row.get("status", "waiting")),
                    )
                )
        self.queue_items = loaded_items

    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.download_dir_var.get())
        if selected:
            self.download_dir_var.set(selected)
            self.folder_summary_var.set(selected)

    def open_download_folder(self) -> None:
        folder = self.download_dir_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showinfo("Folder", "Please choose a valid output folder first.")
            return
        try:
            if sys.platform == "darwin":
                subprocess.run(["open", folder], check=False)
            elif os.name == "nt":
                os.startfile(folder)  # type: ignore[attr-defined]
            else:
                subprocess.run(["xdg-open", folder], check=False)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Folder", f"Could not open the folder: {exc}")

    def paste_clipboard(self) -> None:
        try:
            value = self.root.clipboard_get().strip()
        except tk.TclError:
            value = ""
        if value:
            self.url_var.set(value)

    def add_to_queue(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Missing URL", "Paste a video or playlist URL first.")
            return
        title = self._probe_title(url)
        self.queue_items.append(DownloadItem(url=url, title=title))
        self._refresh_queue_view()
        self._save_queue()
        self.status_var.set(f"Added: {title}")

    def _probe_title(self, url: str) -> str:
        try:
            with YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
                info = ydl.extract_info(url, download=False)
            if "entries" in info and info["entries"]:
                return f"[Playlist] {info.get('title', 'untitled')}"
            return info.get("title", url)
        except Exception:
            return url

    def _refresh_queue_view(self) -> None:
        self.queue_list.delete(0, tk.END)
        for idx, item in enumerate(self.queue_items, start=1):
            self.queue_list.insert(tk.END, f"{idx}. [{item.status}] {item.title}")
            self.queue_list.itemconfig(idx - 1, fg=self._status_color(item.status))
        self.queue_summary_var.set(f"Queue: {len(self.queue_items)} items")

    def _status_color(self, status: str) -> str:
        lowered = status.lower()
        if "done" in lowered:
            return "#1f6f43"
        if "downloading" in lowered:
            return "#0f5050"
        if "error" in lowered:
            return "#9f2d20"
        if "cancelled" in lowered:
            return "#ffffff"
        return "#ffffff"

    def load_selected_to_form(self, _event: tk.Event) -> None:
        selected = self.queue_list.curselection()
        if selected:
            self.url_var.set(self.queue_items[selected[0]].url)

    def remove_selected(self) -> None:
        selected = self.queue_list.curselection()
        for idx in sorted(selected, reverse=True):
            del self.queue_items[idx]
        self._refresh_queue_view()
        self._save_queue()

    def move_selected_up(self) -> None:
        selected = list(self.queue_list.curselection())
        if not selected or selected[0] == 0:
            return
        for idx in selected:
            self.queue_items[idx - 1], self.queue_items[idx] = self.queue_items[idx], self.queue_items[idx - 1]
        self._refresh_queue_view()
        self._save_queue()
        for idx in [i - 1 for i in selected]:
            self.queue_list.selection_set(idx)

    def move_selected_down(self) -> None:
        selected = list(self.queue_list.curselection())
        if not selected or selected[-1] >= len(self.queue_items) - 1:
            return
        for idx in reversed(selected):
            self.queue_items[idx + 1], self.queue_items[idx] = self.queue_items[idx], self.queue_items[idx + 1]
        self._refresh_queue_view()
        self._save_queue()
        for idx in [i + 1 for i in selected]:
            self.queue_list.selection_set(idx)

    def clear_queue(self) -> None:
        if self.downloading:
            messagebox.showinfo("Download in progress", "Stop the current download before clearing the queue.")
            return
        self.queue_items.clear()
        self._refresh_queue_view()
        self._save_queue()

    def start_selected(self) -> None:
        selected = self.queue_list.curselection()
        if not selected:
            messagebox.showinfo("No selection", "Select one or more items from the queue.")
            return
        self.queue_items = [self.queue_items[i] for i in selected]
        self._refresh_queue_view()
        self._save_queue()
        self.start_queue()

    def start_queue(self) -> None:
        if self.downloading:
            messagebox.showinfo("Download in progress", "A download is already running.")
            return
        if not self.queue_items:
            messagebox.showerror("Empty queue", "Add at least one URL to the queue.")
            return
        out_dir = self.download_dir_var.get().strip()
        os.makedirs(out_dir, exist_ok=True)
        self.downloading = True
        self.cancel_requested = False
        self.progress_var.set(0)
        threading.Thread(target=self._queue_worker, args=(out_dir,), daemon=True).start()

    def stop_download(self) -> None:
        if self.downloading:
            self.cancel_requested = True
            self.status_var.set("Cancelling...")

    def _queue_worker(self, out_dir: str) -> None:
        for idx, item in enumerate(self.queue_items):
            if self.cancel_requested:
                item.status = "cancelled"
                self.event_queue.put(("refresh_queue", None))
                self._save_queue()
                break
            item.status = "downloading"
            self.event_queue.put(("refresh_queue", None))
            try:
                self._download_one(item.url, out_dir)
                item.status = "done"
                self._append_history(item, "done")
            except Exception as exc:  # noqa: BLE001
                error_text = self._format_download_error(exc)
                item.status = f"error: {error_text}"
                self._append_history(item, f"error: {error_text}")
            self.event_queue.put(("refresh_queue", None))
            self._save_queue()
            self.event_queue.put(("status", f"Processed {idx + 1}/{len(self.queue_items)}"))
        self.event_queue.put(("queue_done", "Queue finished."))

    def _build_format_string(self) -> str:
        if self.format_var.get() in {"mp3", "wav"}:
            return "bestaudio/best"
        return self.RESOLUTION_RULES.get(self.resolution_var.get(), self.RESOLUTION_RULES["Best"])

    def _format_download_error(self, exc: Exception) -> str:
        message = str(exc).strip() or exc.__class__.__name__
        replacements = {
            "ERROR:": "",
            "Unsupported URL": "Unsupported link",
            "Video unavailable": "Video unavailable",
            "Requested format is not available": "The selected format or resolution is not available",
            "Sign in to confirm your age": "This video is age-restricted",
        }
        for source, target in replacements.items():
            message = message.replace(source, target)
        return " ".join(message.split())[:180]

    def _download_one(self, url: str, out_dir: str) -> None:
        selected_format = self.format_var.get()

        def progress_hook(data: dict) -> None:
            if self.cancel_requested:
                raise Exception("Cancelled by user")
            if data.get("status") == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                downloaded = data.get("downloaded_bytes", 0)
                if total:
                    self.event_queue.put(("progress", max(0.0, min(100.0, (downloaded / total) * 100))))
                self.event_queue.put(("status", "Downloading..."))

        ydl_opts = {
            "format": self._build_format_string(),
            "outtmpl": os.path.join(out_dir, "%(title).180s.%(ext)s"),
            "noplaylist": not self.playlist_var.get(),
            "progress_hooks": [progress_hook],
            "quiet": True,
            "no_warnings": True,
            "retries": 3,
            "fragment_retries": 3,
            "skip_unavailable_fragments": True,
            "writethumbnail": self.thumb_var.get(),
            "writesubtitles": self.subtitle_var.get(),
            "writeautomaticsub": self.subtitle_var.get(),
            "subtitleslangs": ["pl", "en"],
        }
        if selected_format in {"mp4", "mkv", "webm"}:
            ydl_opts["merge_output_format"] = selected_format
        elif selected_format == "mp3":
            ydl_opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": self.audio_codec_var.get(),
                "preferredquality": self.audio_bitrate_var.get(),
            }]
        elif selected_format == "wav":
            ydl_opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}]

        with YoutubeDL(ydl_opts) as ydl:
            if self.cancel_requested:
                raise Exception("Cancelled by user")
            ydl.download([url])

    def _append_history(self, item: DownloadItem, result: str) -> None:
        existing = []
        if os.path.exists(HISTORY_PATH):
            try:
                with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = []
        existing.append(
            {
                "time": datetime.now().isoformat(timespec="seconds"),
                "title": item.title,
                "url": item.url,
                "format": self.format_var.get(),
                "resolution": self.resolution_var.get(),
                "result": result,
            }
        )
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(existing[-300:], f, indent=2, ensure_ascii=False)
        self.event_queue.put(("refresh_history", None))

    def _load_history_view(self) -> None:
        self.history_list.delete(0, tk.END)
        if not os.path.exists(HISTORY_PATH):
            self.history_summary_var.set("History: 0 entries")
            return
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                entries = json.load(f)
        except Exception:
            self.history_summary_var.set("History: read error")
            return
        for row in reversed(entries[-60:]):
            self.history_list.insert(tk.END, f"{row['time']} | {row['result']} | {row['title']}")
        self.history_summary_var.set(f"History: {len(entries)} entries")

    def clear_history(self) -> None:
        if os.path.exists(HISTORY_PATH):
            os.remove(HISTORY_PATH)
        self._load_history_view()
        self.status_var.set("History cleared.")

    def _process_events(self) -> None:
        try:
            while True:
                event, payload = self.event_queue.get_nowait()
                if event == "progress":
                    self.progress_var.set(payload)
                elif event == "status":
                    self.status_var.set(payload)
                elif event == "refresh_queue":
                    self._refresh_queue_view()
                elif event == "refresh_history":
                    self._load_history_view()
                elif event == "queue_done":
                    self.downloading = False
                    self.cancel_requested = False
                    self.status_var.set(payload)
                    messagebox.showinfo("Done", payload)
        except queue.Empty:
            pass
        finally:
            self.root.after(120, self._process_events)
    
    def check_update(self):
        try:
            url = "https://api.github.com/repos/alpaka111/AlpakaYTPro/releases/latest"

            with urllib.request.urlopen(url, timeout=5) as r:
                data = json.loads(r.read().decode())

            latest = data["tag_name"].replace("v", "")

            if latest != APP_VERSION:
                if messagebox.askyesno(
                    "Update available",
                    f"New version: {latest}\nYour version: {APP_VERSION}\n\nOpen GitHub?"
                ):
                    webbrowser.open(data["html_url"])
            else:
                self.status_var.set("The program is up to date.")

        except Exception:
            self.status_var.set("Failed to check for updates.")
    

def main() -> None:
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    app.url_entry.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()
