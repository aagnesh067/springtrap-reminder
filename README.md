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

    git clone https://github.com/aagnesh067/springtrap-reminder.git
    cd springtrap-reminder

2. Install dependencies:

    pip install -r requirements.txt

3. Run the app:

    python springtrap.py

Or run silently with no console window:

    pythonw springtrap.py

## Time Input Formats

| Input Example | Meaning |
| :--- | :--- |
| `5` | 5 minutes from now |
| `0.5` | 30 seconds from now |
| `30s` | 30 seconds from now |
| `10s` | 10 seconds from now |
| `21:30` | Next occurrence of 9:30:00 PM (24-hour clock) |
| `21:30:45` | Next occurrence of 9:30:45 PM (rolls over to tomorrow if already passed) |

## Controls and Shortcuts

- Enter — Add a task from either input box.
- Test Scare — Preview the GIF animation, shake, and audio immediately.
- X (Window Close) — Hides the app to the Windows system tray (does not quit).
- Tray Menu — Right-click the Springtrap icon near your clock for Open Window, Test Scare, or Quit.
- Esc (during alert) — Stops audio and dismisses the active reminder popup.
- Quit (footer button) — Fully exits the app, stops audio, and removes the tray icon.

## Customization

Edit the tweakable knobs at the top of `springtrap.py`:

    GIF_NAME = "jumpscare.gif"
    ICON_IMAGE_CANDIDATES = ("apg52iyugfth1.jpg", "springtrap.png", "jumpscare.gif")
    SOUND_CANDIDATES = ("alert.mp3", "alert.wav", "alert.ogg")
    SHOW_GIF = True           # Set to False for audio-only + compact alert card
    MAX_HEIGHT_RATIO = 0.72   # GIF height relative to screen height
    SHAKE_PX = 18             # Shake intensity during GIF jumpscare
    SNOOZE_MINUTES = 1        # Snooze delay in minutes
    VOLUME = 0.9              # Audio volume (0.0 to 1.0)
    LOCK_PORT = 47291         # Prevents duplicate instances running at once

## Run Automatically on Windows Startup

Run this in PowerShell (adjust the folder path if you cloned it somewhere else):

    $pyw = (Get-Command pythonw.exe).Source
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\SpringtrapReminder.lnk")
    $shortcut.TargetPath = $pyw
    $shortcut.Arguments = "D:\SpringtrapReminder\springtrap.py --startup"
    $shortcut.WorkingDirectory = "D:\SpringtrapReminder"
    $shortcut.Save()

To turn off auto-start later, press `Win + R`, type `shell:startup`, and delete `SpringtrapReminder.lnk`.

## Troubleshooting

Already running popup — Another instance is holding port `47291`. Check your system tray (or expand the `^` arrow near the clock), or run this in PowerShell:

    Stop-Process -Name pythonw -Force -ErrorAction SilentlyContinue

- No sound on alert — Confirm `alert.mp3` (or `.wav` / `.ogg`) is in the same folder as `springtrap.py` and check `VOLUME`.
- Silent failure on startup — Run `python springtrap.py` once in PowerShell or CMD to see any error message.
- GIF looks slow or heavy — Lower `MAX_HEIGHT_RATIO` (for example, `0.5`) or set `SHOW_GIF = False` inside `springtrap.py`.
