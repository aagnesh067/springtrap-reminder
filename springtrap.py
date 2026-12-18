import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageDraw, ImageTk, ImageSequence
from datetime import datetime, timedelta
import pystray
import pygame
import random
import socket
import json
import math
import time
import uuid
import sys

# --- TWEAKABLE KNOBS ---
GIF_NAME = "jumpscare.gif"
ICON_IMAGE_CANDIDATES = ("apg52iyugfth1.jpg", "springtrap.png", "jumpscare.gif")
SOUND_CANDIDATES = ("alert.mp3", "alert.wav", "alert.ogg")
SHOW_GIF = True           # Set to False for audio-only + compact alert card
MAX_HEIGHT_RATIO = 0.72   # GIF height relative to screen height
SHAKE_PX = 18             # Shake intensity during GIF jumpscare
SNOOZE_MINUTES = 1        # Snooze delay in minutes
VOLUME = 0.9              # Audio volume (0.0 to 1.0)
LOCK_PORT = 47291         # Prevents duplicate instances running at once
# -----------------------

BG_MAIN = "#0D0F0C"
CARD_BG = "#161A14"
CARD_BORDER = "#242B20"
CARD_OVERDUE = "#5C2626"
INPUT_BG = "#0F120E"
ACCENT = "#8CC63F"
ACCENT_HOVER = "#9ED84F"
TEXT_PRIMARY = "#F1F5EC"
TEXT_MUTED = "#8A9482"
DANGER = "#2A1818"
DANGER_TEXT = "#FF6B6B"
DANGER_HOVER = "#3D2020"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GIF_PATH = os.path.join(BASE_DIR, GIF_NAME)
TASKS_PATH = os.path.join(BASE_DIR, "tasks.json")
TRANSPARENT_COLOR = "#010101"

ctk.set_appearance_mode("dark")


def acquire_instance_lock():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", LOCK_PORT))
        sock.listen(1)
        return sock
    except OSError:
        sock.close()
        return None


def find_sound_path():
    for name in SOUND_CANDIDATES:
        path = os.path.join(BASE_DIR, name)
        if os.path.exists(path):
            return path
    return None


def build_tray_icon_image():
    for name in ICON_IMAGE_CANDIDATES:
        path = os.path.join(BASE_DIR, name)
        if os.path.exists(path):
            try:
                with Image.open(path) as img:
                    rgba = img.convert("RGBA")
                    w, h = rgba.size
                    side = min(w, h)
                    left = (w - side) // 2
                    top = (h - side) // 2
                    cropped = rgba.crop((left, top, left + side, top + side))
                    return cropped.resize((64, 64), Image.Resampling.LANCZOS)
            except Exception:
                pass

    img = Image.new("RGBA", (64, 64), (13, 15, 12, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((8, 8, 56, 56), radius=14, fill=(140, 198, 63, 255))
    draw.ellipse((19, 22, 29, 32), fill=(13, 15, 12, 255))
    draw.ellipse((35, 22, 45, 32), fill=(13, 15, 12, 255))
    draw.rectangle((20, 40, 44, 46), fill=(13, 15, 12, 255))
    return img

def init_mixer():
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init()
        except Exception:
            return False
    return True


def play_sound():
    sound_path = find_sound_path()
    if not sound_path or not init_mixer():
        return
    try:
        pygame.mixer.music.load(sound_path)
        pygame.mixer.music.set_volume(VOLUME)
        pygame.mixer.music.play()
    except Exception:
        pass


def stop_sound():
    if pygame.mixer.get_init() is not None:
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass


def load_tasks():
    if not os.path.exists(TASKS_PATH):
        return []
    try:
        with open(TASKS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [
                t for t in data
                if isinstance(t, dict) and "id" in t and "text" in t and "due" in t
            ]
    except Exception:
        pass
    return []


def save_tasks(tasks):
    tmp = TASKS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)
    os.replace(tmp, TASKS_PATH)


def parse_due_time(raw):
    raw = raw.strip().lower()
    if not raw:
        raise ValueError("Enter minutes (5), seconds (30s), or time (HH:MM or HH:MM:SS).")
    if raw.endswith("s"):
        secs = float(raw[:-1].strip())
        if not math.isfinite(secs) or secs < 0:
            raise ValueError("Seconds must be a valid non-negative number.")
        return time.time() + secs
    if ":" in raw:
        parts = raw.split(":")
        if len(parts) not in (2, 3):
            raise ValueError("Use HH:MM or HH:MM:SS (e.g., 21:30 or 21:30:45).")
        hour, minute = int(parts[0]), int(parts[1])
        second = int(parts[2]) if len(parts) == 3 else 0
        if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
            raise ValueError("Hour must be 0-23, minute 0-59, second 0-59.")
        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=second, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return target.timestamp()
    mins = float(raw)
    if not math.isfinite(mins) or mins < 0:
        raise ValueError("Minutes must be a valid non-negative number.")
    return time.time() + mins * 60


def format_due_badge(ts):
    when = datetime.fromtimestamp(ts).strftime("%H:%M:%S")
    delta = ts - time.time()
    if delta <= 0:
        return f"OVERDUE • {when}", True
    remaining = math.ceil(delta)
    hours, rem = divmod(remaining, 3600)
    mins, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {mins:02d}m {secs:02d}s • {when}", False
    if mins > 0:
        return f"{mins}m {secs:02d}s • {when}", False
    return f"{secs}s • {when}", False


def load_gif_frames(path, target_height):
    frames, delays = [], []
    with Image.open(path) as gif:
        for frame in ImageSequence.Iterator(gif):
            rgba = frame.convert("RGBA")
            w, h = rgba.size
            scale = target_height / max(1, h)
            new_size = (max(1, int(w * scale)), max(1, int(target_height)))
            resized = rgba.resize(new_size, Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", new_size, (1, 1, 1, 255))
            composited = Image.alpha_composite(bg, resized).convert("RGB")
            frames.append(ImageTk.PhotoImage(composited))
            delays.append(max(20, int(frame.info.get("duration") or 40)))
    return frames, delays


class SpringtrapApp:
    def __init__(self, root, start_in_tray=False):
        self.root = root
        self.root.title("Springtrap Reminder")
        self.root.geometry("460x660")
        self.root.minsize(400, 540)
        self.root.configure(fg_color=BG_MAIN)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        self.tasks = load_tasks()
        self.rendered_order = None
        self.task_cards = {}
        self.last_badges = {}

        self.popup = None
        self.active_task = None
        self.active_is_test = False
        self.frames, self.delays = [], []
        self.frame_index = 0
        self.anim_job = None
        self.shake_job = None
        self.check_job = None
        self.base_x = 0
        self.base_y = 0
        self.tray_icon = None
        self.is_quitting = False

        if SHOW_GIF and os.path.exists(GIF_PATH):
            target_h = int(self.root.winfo_screenheight() * MAX_HEIGHT_RATIO)
            try:
                self.frames, self.delays = load_gif_frames(GIF_PATH, target_h)
            except Exception:
                self.frames, self.delays = [], []

        init_mixer()
        self.build_ui()
        self.render_tasks(force=True)
        self.setup_tray_icon()

        if start_in_tray:
            self.root.withdraw()

        self.check_job = self.root.after(1000, self.check_due_tasks)

    def setup_tray_icon(self):
        menu = pystray.Menu(
            pystray.MenuItem("Open Window", self._tray_show_window, default=True),
            pystray.MenuItem("Test Scare", self._tray_test_scare),
            pystray.MenuItem("Quit", self._tray_quit),
        )
        self.tray_icon = pystray.Icon(
            "SpringtrapReminder",
            build_tray_icon_image(),
            "Springtrap Reminder",
            menu,
        )
        self.tray_icon.run_detached()

    def _tray_show_window(self, icon, item):
        self.root.after(0, self.show_window)

    def _tray_test_scare(self, icon, item):
        self.root.after(0, lambda: self.trigger_scare(None, is_test=True))

    def _tray_quit(self, icon, item):
        self.root.after(0, self.quit_app)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_to_tray(self):
        self.root.withdraw()

    def build_ui(self):
        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(20, 12))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(
            title_col, text="springtrap", font=("Segoe UI Variable Display", 26, "bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col, text="pending tasks & scares", font=("Segoe UI", 12),
            text_color=TEXT_MUTED,
        ).pack(anchor="w")

        ctk.CTkButton(
            header, text="Test Scare", command=lambda: self.trigger_scare(None, is_test=True),
            fg_color=CARD_BG, hover_color=CARD_BORDER, border_width=1,
            border_color=CARD_BORDER, text_color=ACCENT, corner_radius=20,
            height=34, width=96, font=("Segoe UI", 12, "bold"),
        ).pack(side="right", pady=6)

        add_card = ctk.CTkFrame(
            self.root, fg_color=CARD_BG, border_width=1,
            border_color=CARD_BORDER, corner_radius=20,
        )
        add_card.pack(fill="x", padx=20, pady=(0, 16))

        self.task_entry = ctk.CTkEntry(
            add_card, placeholder_text="What should I remind you about?",
            fg_color=INPUT_BG, border_width=1, border_color=CARD_BORDER,
            text_color=TEXT_PRIMARY, placeholder_text_color=TEXT_MUTED,
            corner_radius=14, height=42, font=("Segoe UI", 13),
        )
        self.task_entry.pack(fill="x", padx=14, pady=(14, 10))
        self.task_entry.bind("<Return>", lambda e: self.add_task())

        bottom_row = ctk.CTkFrame(add_card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=14, pady=(0, 6))

        self.time_entry = ctk.CTkEntry(
            bottom_row, placeholder_text="5 (min), 30s, or HH:MM:SS",
            fg_color=INPUT_BG, border_width=1, border_color=CARD_BORDER,
            text_color=TEXT_PRIMARY, placeholder_text_color=TEXT_MUTED,
            corner_radius=14, height=38, font=("Segoe UI", 13),
        )
        self.time_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.time_entry.insert(0, "5")
        self.time_entry.bind("<Return>", lambda e: self.add_task())

        ctk.CTkButton(
            bottom_row, text="Add", command=self.add_task,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color="#0D0F0C",
            corner_radius=19, height=38, width=92, font=("Segoe UI", 13, "bold"),
        ).pack(side="right")

        ctk.CTkLabel(
            add_card, text="5 = 5 min  •  30s = 30 sec  •  21:30:45 = clock time",
            font=("Segoe UI", 10), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(0, 12))

        sec_row = ctk.CTkFrame(self.root, fg_color="transparent")
        sec_row.pack(fill="x", padx=24, pady=(0, 6))
        ctk.CTkLabel(sec_row, text="QUEUE", font=("Segoe UI", 11, "bold"), text_color=TEXT_MUTED).pack(side="left")
        self.count_label = ctk.CTkLabel(sec_row, text="0", font=("Segoe UI", 11, "bold"), text_color=ACCENT)
        self.count_label.pack(side="right")

        self.queue_frame = ctk.CTkScrollableFrame(
            self.root, fg_color="transparent",
            scrollbar_button_color=CARD_BORDER, scrollbar_button_hover_color=TEXT_MUTED,
        )
        self.queue_frame.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        footer = ctk.CTkFrame(self.root, fg_color="transparent")
        footer.pack(fill="x", padx=20, pady=(4, 16))
        sound_path = find_sound_path()
        sound_text = f"● {os.path.basename(sound_path)}" if sound_path else "○ No audio file"
        gif_text = "GIF on" if (SHOW_GIF and self.frames) else "Audio-only"
        ctk.CTkLabel(
            footer, text=f"{sound_text}  •  {gif_text}  •  [X] -> tray",
            font=("Segoe UI", 11), text_color=TEXT_MUTED,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            footer, text="Quit", command=self.quit_app,
            fg_color=DANGER, hover_color=DANGER_HOVER, text_color=DANGER_TEXT,
            corner_radius=16, height=28, width=64, font=("Segoe UI", 11, "bold"),
        ).pack(side="right")

    def add_task(self):
        text = self.task_entry.get().strip()
        if not text:
            messagebox.showwarning("Missing task", "Type what task should haunt you.", parent=self.root)
            return
        try:
            due = parse_due_time(self.time_entry.get())
        except (ValueError, OverflowError) as err:
            messagebox.showwarning("Invalid time", str(err), parent=self.root)
            return
        self.tasks.append({"id": str(uuid.uuid4()), "text": text, "due": due})
        self.tasks.sort(key=lambda t: t["due"])
        save_tasks(self.tasks)
        self.task_entry.delete(0, "end")
        self.render_tasks(force=True)

    def delete_task(self, task_id):
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        save_tasks(self.tasks)
        self.render_tasks(force=True)

    def render_tasks(self, force=False):
        self.tasks.sort(key=lambda t: t["due"])
        current_order = [(t["id"], t["text"]) for t in self.tasks]

        if force or current_order != self.rendered_order:
            for widget in self.queue_frame.winfo_children():
                widget.destroy()
            self.task_cards, self.last_badges = {}, {}
            self.rendered_order = current_order
            self.count_label.configure(text=str(len(self.tasks)))

            if not self.tasks:
                empty = ctk.CTkFrame(
                    self.queue_frame, fg_color=CARD_BG, corner_radius=18,
                    border_width=1, border_color=CARD_BORDER,
                )
                empty.pack(fill="x", padx=6, pady=6)
                ctk.CTkLabel(
                    empty, text="All quiet in the vents.\nAdd a reminder above.",
                    font=("Segoe UI", 13), text_color=TEXT_MUTED, justify="center",
                ).pack(pady=28)
                return

            for task in self.tasks:
                tid = task["id"]
                badge_text, is_overdue = format_due_badge(task["due"])
                card = ctk.CTkFrame(
                    self.queue_frame, fg_color=CARD_BG, border_width=1,
                    border_color=(CARD_OVERDUE if is_overdue else CARD_BORDER), corner_radius=18,
                )
                card.pack(fill="x", padx=6, pady=5)

                left = ctk.CTkFrame(card, fg_color="transparent")
                left.pack(side="left", fill="x", expand=True, padx=(16, 8), pady=12)
                ctk.CTkLabel(
                    left, text=task["text"], font=("Segoe UI", 14, "bold"),
                    text_color=TEXT_PRIMARY, anchor="w", wraplength=290, justify="left",
                ).pack(anchor="w")
                badge_label = ctk.CTkLabel(
                    left, text=badge_text, font=("Segoe UI", 11, "bold"),
                    text_color=(DANGER_TEXT if is_overdue else ACCENT), anchor="w",
                )
                badge_label.pack(anchor="w", pady=(2, 0))

                ctk.CTkButton(
                    card, text="✕", command=lambda i=tid: self.delete_task(i),
                    fg_color="transparent", hover_color=DANGER, text_color=TEXT_MUTED,
                    corner_radius=16, width=32, height=32, font=("Segoe UI", 13, "bold"),
                ).pack(side="right", padx=(0, 12))

                self.task_cards[tid] = (card, badge_label)
                self.last_badges[tid] = (badge_text, is_overdue)
            return

        for task in self.tasks:
            tid = task["id"]
            if tid not in self.task_cards:
                continue
            badge_text, is_overdue = format_due_badge(task["due"])
            state = (badge_text, is_overdue)
            if self.last_badges.get(tid) != state:
                self.last_badges[tid] = state
                card, badge_label = self.task_cards[tid]
                badge_label.configure(
                    text=badge_text, text_color=(DANGER_TEXT if is_overdue else ACCENT)
                )
                card.configure(border_color=(CARD_OVERDUE if is_overdue else CARD_BORDER))

    def check_due_tasks(self):
        if self.is_quitting:
            return
        self.render_tasks()
        if self.popup is None and self.tasks:
            now = time.time()
            due_tasks = [t for t in self.tasks if t["due"] <= now]
            if due_tasks:
                due_tasks.sort(key=lambda t: t["due"])
                self.trigger_scare(due_tasks[0], is_test=False)
        self.check_job = self.root.after(1000, self.check_due_tasks)

    def trigger_scare(self, task, is_test=False):
        if self.popup is not None or self.is_quitting:
            return
        self.active_task = task
        self.active_is_test = is_test
        task_text = "Testing audio & popup" if is_test else task["text"]
        play_sound()

        self.popup = tk.Toplevel(self.root)
        self.popup.overrideredirect(True)
        self.popup.wm_attributes("-topmost", True)
        self.popup.bind("<Escape>", lambda e: self.dismiss())

        use_gif = SHOW_GIF and len(self.frames) > 0
        if use_gif:
            self.popup.wm_attributes("-transparentcolor", TRANSPARENT_COLOR)
            self.popup.config(bg=TRANSPARENT_COLOR)
            self.img_label = tk.Label(self.popup, image=self.frames[0], bg=TRANSPARENT_COLOR, bd=0)
            self.img_label.pack()
        else:
            self.popup.config(bg=BG_MAIN)

        card = ctk.CTkFrame(
            self.popup, fg_color=CARD_BG,
            bg_color=(TRANSPARENT_COLOR if use_gif else BG_MAIN),
            border_width=1, border_color=ACCENT, corner_radius=22,
        )
        card.pack(fill="x", padx=(24 if use_gif else 0), pady=((6, 0) if use_gif else 0))

        ctk.CTkLabel(
            card, text="PENDING TASK" if not is_test else "TEST SCARE",
            font=("Segoe UI", 11, "bold"), text_color=ACCENT,
        ).pack(pady=(14, 2), padx=22)
        ctk.CTkLabel(
            card, text=task_text, font=("Segoe UI Variable Display", 18, "bold"),
            text_color=TEXT_PRIMARY, wraplength=420, justify="center",
        ).pack(pady=(0, 12), padx=22)

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(pady=(0, 14), padx=22)
        ctk.CTkButton(
            btn_row, text=("Close Test" if is_test else "Done"), command=self.dismiss,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color="#0D0F0C",
            corner_radius=18, height=36, width=110, font=("Segoe UI", 13, "bold"),
        ).pack(side="left", padx=6)

        if not is_test:
            ctk.CTkButton(
                btn_row, text=f"Snooze {SNOOZE_MINUTES}m", command=self.snooze,
                fg_color=INPUT_BG, hover_color=CARD_BORDER, border_width=1,
                border_color=CARD_BORDER, text_color=TEXT_PRIMARY,
                corner_radius=18, height=36, width=110, font=("Segoe UI", 13, "bold"),
            ).pack(side="left", padx=6)

        self.popup.update_idletasks()
        win_w = self.popup.winfo_reqwidth()
        win_h = self.popup.winfo_reqheight()
        self.base_x = (self.popup.winfo_screenwidth() - win_w) // 2
        self.base_y = (self.popup.winfo_screenheight() - win_h) // 2
        self.popup.geometry(f"{win_w}x{win_h}+{self.base_x}+{self.base_y}")
        self.popup.lift()
        self.popup.focus_force()

        if use_gif:
            self.frame_index = 0
            self.animate_gif()
            self.shake_window()

    def animate_gif(self):
        if self.popup is None or not self.popup.winfo_exists():
            return
        self.img_label.config(image=self.frames[self.frame_index])
        delay = self.delays[self.frame_index]
        self.frame_index = (self.frame_index + 1) % len(self.frames)
        self.anim_job = self.root.after(delay, self.animate_gif)

    def shake_window(self):
        if self.popup is None or not self.popup.winfo_exists():
            return
        dx = random.randint(-SHAKE_PX, SHAKE_PX)
        dy = random.randint(-SHAKE_PX, SHAKE_PX)
        self.popup.geometry(f"+{self.base_x + dx}+{self.base_y + dy}")
        self.shake_job = self.root.after(30, self.shake_window)

    def stop_jobs(self):
        if self.anim_job:
            self.root.after_cancel(self.anim_job)
            self.anim_job = None
        if self.shake_job:
            self.root.after_cancel(self.shake_job)
            self.shake_job = None

    def close_popup(self):
        self.stop_jobs()
        stop_sound()
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None
        self.active_task = None
        self.active_is_test = False

    def dismiss(self):
        if not self.active_is_test and self.active_task is not None:
            done_id = self.active_task["id"]
            self.tasks = [t for t in self.tasks if t["id"] != done_id]
            save_tasks(self.tasks)
        self.close_popup()
        self.render_tasks(force=True)

    def snooze(self):
        if not self.active_is_test and self.active_task is not None:
            snooze_id = self.active_task["id"]
            for t in self.tasks:
                if t["id"] == snooze_id:
                    t["due"] = time.time() + SNOOZE_MINUTES * 60
                    break
            save_tasks(self.tasks)
        self.close_popup()
        self.render_tasks(force=True)

    def quit_app(self):
        self.is_quitting = True
        if self.check_job:
            self.root.after_cancel(self.check_job)
            self.check_job = None
        self.close_popup()
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.root.destroy()


if __name__ == "__main__":
    start_in_tray = "--startup" in sys.argv
    lock_sock = acquire_instance_lock()
    if lock_sock is None:
        if not start_in_tray:
            tmp = tk.Tk()
            tmp.withdraw()
            messagebox.showinfo(
                "Springtrap Reminder",
                "Springtrap Reminder is already running.\nCheck your system tray to open it.",
            )
            tmp.destroy()
        raise SystemExit

    try:
        root = ctk.CTk()
        app = SpringtrapApp(root, start_in_tray=start_in_tray)
        root.mainloop()
    finally:
        lock_sock.close()