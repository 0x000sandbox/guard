#!/usr/bin/env python3
"""
C2 GUI Client – Live Screen Stream
Fetches a new screenshot every N milliseconds, providing a live view.
"""

import base64
import io
import tkinter as tk
from tkinter import messagebox

try:
    import requests
except ImportError:
    raise ImportError("requests is missing. Install: pip install requests")

try:
    from PIL import Image, ImageTk
except ImportError:
    raise ImportError("Pillow is missing. Install: pip install Pillow")

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
SERVER_URL = "http://127.0.0.1:5000/screenshot"   # Your C2 endpoint
API_KEY = "your-secret-key"                       # Optional
REFRESH_MS = 500                                  # 0.5 second update
MAX_IMAGE_SIZE = (800, 600)                      # Display limit
MAX_DECODE_BYTES = 5 * 1024 * 1024              # 5 MB max base64 size

# ------------------------------------------------------------------
# Main Application
# ------------------------------------------------------------------
class C2LiveClient:
    def __init__(self, root):
        self.root = root
        self.root.title("C2 Live Screen Viewer")
        self.root.geometry("900x700")

        # --- Control Panel ---
        self.control_frame = tk.Frame(root)
        self.control_frame.pack(pady=10)

        self.start_btn = tk.Button(
            self.control_frame,
            text="▶ Start Live",
            command=self.start_live,
            bg="#4CAF50", fg="white", padx=15
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = tk.Button(
            self.control_frame,
            text="⏹ Stop",
            command=self.stop_live,
            bg="#f44336", fg="white", padx=15,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # Interval label and entry (optional)
        tk.Label(self.control_frame, text="Interval (ms):").pack(side=tk.LEFT, padx=(20,5))
        self.interval_var = tk.StringVar(value=str(REFRESH_MS))
        self.interval_entry = tk.Entry(
            self.control_frame,
            textvariable=self.interval_var,
            width=6
        )
        self.interval_entry.pack(side=tk.LEFT, padx=5)
        self.interval_entry.bind("<Return>", lambda e: self.update_interval())

        # --- Canvas ---
        self.canvas = tk.Canvas(root, bg="#2b2b2b", width=800, height=600)
        self.canvas.pack(padx=20, pady=10, expand=True, fill=tk.BOTH)

        # --- Status Bar ---
        self.status_var = tk.StringVar(value="Ready")
        self.status_bar = tk.Label(
            root,
            textvariable=self.status_var,
            bd=1, relief=tk.SUNKEN, anchor=tk.W
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # --- Internal state ---
        self.current_image = None
        self.running = False
        self.after_id = None
        self.interval_ms = REFRESH_MS

    def update_interval(self):
        """Update refresh interval from entry field."""
        try:
            new_val = int(self.interval_var.get())
            if new_val >= 100:
                self.interval_ms = new_val
                self.status_var.set(f"Interval set to {new_val} ms")
            else:
                raise ValueError("Interval must be >= 100 ms")
        except ValueError as e:
            messagebox.showerror("Invalid Interval", str(e))
            self.interval_var.set(str(self.interval_ms))

    def start_live(self):
        """Begin periodic fetching."""
        if self.running:
            return
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("Live stream started")
        self._fetch_loop()

    def stop_live(self):
        """Stop periodic fetching."""
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("Live stream stopped")

    def _fetch_loop(self):
        """Called repeatedly via after()."""
        if not self.running:
            return

        # Fetch and display one screenshot
        self._fetch_and_display()

        # Schedule next call
        self.after_id = self.root.after(self.interval_ms, self._fetch_loop)

    def _fetch_and_display(self):
        """Single fetch/display operation with error handling."""
        try:
            headers = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}
            resp = requests.get(SERVER_URL, headers=headers, timeout=5)
            resp.raise_for_status()
            data = resp.json()

            if "screenshot" not in data:
                raise ValueError("JSON missing 'screenshot'")

            b64 = data["screenshot"]
            if not isinstance(b64, str) or len(b64) == 0:
                raise ValueError("Empty or invalid screenshot data")

            if len(b64) > MAX_DECODE_BYTES:
                raise ValueError(f"Data too large ({len(b64)} bytes)")

            img_data = base64.b64decode(b64)

            # Security: verify image integrity (optional)
            with io.BytesIO(img_data) as f:
                # verify without loading fully
                test_img = Image.open(f)
                test_img.verify()
                f.seek(0)
                img = Image.open(f)

            # Resize to fit canvas
            cw = self.canvas.winfo_width()
            ch = self.canvas.winfo_height()
            if cw <= 1 or ch <= 1:
                cw, ch = 800, 600
            img.thumbnail((cw, ch), Image.Resampling.LANCZOS)

            # Display
            self.current_image = ImageTk.PhotoImage(img)
            self.canvas.delete("all")
            self.canvas.create_image(
                cw // 2, ch // 2,
                anchor=tk.CENTER,
                image=self.current_image
            )
            self.status_var.set(f"Live | {img.width}x{img.height} | {len(img_data)//1024} KB")

        except requests.exceptions.RequestException as e:
            self.status_var.set(f"⚠️ Network error: {e}")
            # Optionally pause or continue – we continue, but show error
        except (ValueError, KeyError, base64.binascii.Error) as e:
            self.status_var.set(f"⚠️ Data error: {e}")
        except Exception as e:
            self.status_var.set(f"⚠️ Unexpected: {e}")

# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = C2LiveClient(root)
    root.mainloop()