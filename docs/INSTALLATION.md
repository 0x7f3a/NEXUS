# Installing NEXUS

NEXUS runs on Linux only and requires Python 3.10 or newer with a graphical session (X11 or
Wayland).

## System packages

Qt needs these runtime libraries. Exact names differ per distribution.

Debian / Ubuntu:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip \
  libgl1 libegl1 libxkbcommon-x11-0 libdbus-1-3 libxcb-cursor0 \
  libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0
```

Fedora:

```bash
sudo dnf install python3 python3-pip libxcb libxkbcommon-x11 dbus-libs mesa-libGL \
  libxcb-cursor xcb-util-wm xcb-util-image xcb-util-keysyms xcb-util-renderutil
```

Arch Linux:

```bash
sudo pacman -S python python-pip libxcb libxkbcommon dbus glib2 libxcb-util xcb-util-cursor
```

Fonts matter for the intended look. Install Inter, Noto Sans or IBM Plex Sans, and a monospace such
as JetBrains Mono or IBM Plex Mono. Qt falls back to DejaVu Sans when none are available.

## Install from source

```bash
git clone https://github.com/0x7f3a/NEXUS.git
cd NEXUS
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

This installs the `nexus` console script from `pyproject.toml`.

Optional extras:

```bash
pip install -e ".[ml]"        # scikit-learn: training and evaluation only
pip install -e ".[semantic]"  # Sentence Transformers: optional semantic backend
pip install -e ".[dev]"       # pytest and scikit-learn for the test suite
```

## First run

```bash
nexus
```

The window opens directly. On first start NEXUS creates:

```text
~/.config/nexus/config.toml
~/.local/share/nexus/nexus.sqlite3
~/.local/share/nexus/nexus.log
~/.cache/nexus/            # ATT&CK downloads, if you refresh
```

Override locations with the standard `XDG_CONFIG_HOME`, `XDG_DATA_HOME` and `XDG_CACHE_HOME`
variables.

## Verify the installation

```bash
nexus --version
python -m pytest
```

Expected: the version string, then a passing test suite. The GUI smoke test is skipped
automatically when Qt or a display backend cannot start.

You can also check the launcher without a window:

```bash
QT_QPA_PLATFORM=offscreen nexus &
sleep 3
kill %1
```

The log file should contain `starting NEXUS` and `window shown`.

## Troubleshooting

**`could not load the Qt platform plugin "xcb"`**
Install the xcb runtime packages listed above. Run with `QT_DEBUG_PLUGINS=1` to see the missing
library. NEXUS already prefers Wayland when available.

**`ImportError: libGL.so.1` or `libxkbcommon`**
A system Qt runtime library is missing; install the distribution packages in the first section.

**Blurry or oversized text on Wayland with fractional scaling**
Set `QT_SCALE_FACTOR=1` or use a whole-number desktop scale. NEXUS uses Qt's High-DPI handling.

**No window, only an error about a graphical session**
Start NEXUS from a desktop terminal, not from an SSH session without forwarding.

**Model or ATT&CK refresh fails**
Recommendations still work with the bundled snapshot and deterministic baseline. Network access is
disabled by default for refresh until you enable it in Settings.

**Broken settings file**
NEXUS falls back to defaults when `config.toml` cannot be parsed. Delete it and restart to
regenerate the documented default file.

## Uninstall

```bash
pip uninstall nexus-attack-path
rm -rf ~/.local/share/nexus ~/.config/nexus ~/.cache/nexus
```

Project JSON files you exported yourself are untouched.

## Optional desktop entry

```ini
[Desktop Entry]
Type=Application
Name=NEXUS
Comment=Attack Path Intelligence Platform
Exec=/path/to/venv/bin/nexus
Icon=/path/to/NEXUS/assets/branding/nexus-icon.png
Terminal=false
Categories=Security;Development;
```

Save as `~/.local/share/applications/nexus.desktop`.
