# Springtrap Reminder

A dark, minimal Windows desktop reminder app themed around FNaF 3 Springtrap, built with Python, CustomTkinter, Pillow, pygame-ce, and pystray. Instead of a quiet notification toast, Springtrap pops up center-screen with an animated GIF, window shake, and audio until you mark the task done or snooze it.

![Springtrap Jumpscare Preview](jumpscare.gif)

## Features

- Dark Rounded UI — Minimalist dark card interface (`#0D0F0C` / `#8CC63F`) inspired by Mochy Music, built with `customtkinter`.
- Flexible Time Input — Schedule reminders by minutes, seconds, or 24-hour clock time (`HH:MM` or `HH:MM:SS`).
- Live Flicker-Free Countdowns — Each task card updates in place down to the second and shifts to red when overdue.
- Persistent Task Queue — Reminders are saved locally in `tasks.json` so they survive restarts.
- Jumpscare Alert Popup — Always-on-top animated GIF with configurable window shake and audio playback (`alert.mp3` / `.wav` / `.ogg`).
- Snooze and Quick Dismiss — Click Done, Snooze 1m, or press `Esc` to silence the active alert.
- System Tray Support — Closing the window hides it to the Windows system tray (using `apg52iyugfth1.jpg`) with Open Window, Test Scare, and Quit.
- Single-Instance Lock — Binds local port `47291` so duplicate copies do not stack up on top of each other.
- Silent Windows Auto-Start — Supports `--startup` with `pythonw.exe` to launch quietly into the system tray when you sign in.

## Repository Contents

| File | Description |
| :--- | :--- |
| `springtrap.py` | Main application script (UI, task scheduler, audio, GIF engine, tray icon) |
| `jumpscare.gif` | Animated GIF displayed during reminder alerts |
| `alert.mp3` | Audio clip played when a reminder triggers |
| `apg52iyugfth1.jpg` | Custom icon image for the Windows system tray and window |
| `springtrap.png` | Fallback Springtrap image asset |
| `requirements.txt` | Python package dependencies |
| `.gitignore` | Keeps local `tasks.json` and `__pycache__/` out of version control |

## Installation and Setup

1. Clone the repository:
   ```powershell
   git clone [https://github.com/aagnesh067/springtrap-reminder.git](https://github.com/aagnesh067/springtrap-reminder.git)
   cd springtrap-reminder
