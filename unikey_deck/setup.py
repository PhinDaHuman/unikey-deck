"""Install, inspect, or undo Fcitx5 + Unikey on SteamOS Desktop Mode.

Standard library only, so it runs on a stock Steam Deck.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

FCITX = "org.fcitx.Fcitx5"
UNIKEY = "org.fcitx.Fcitx5.Addon.Unikey"
PACKAGES = (FCITX, UNIKEY)
KWIN_KEY = ["--file", "kwinrc", "--group", "Wayland", "--key", "InputMethod"]
EXPORTS = Path("/var/lib/flatpak/exports/share/applications")
PROFILE = """\
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=unikey

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=unikey
Layout=

[GroupOrder]
0=Default
"""


class SetupError(Exception):
    pass


def state_file():
    base = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(base) / "unikey-deck" / "state.json"


def profile_file():
    return Path.home() / ".var/app" / FCITX / "config/fcitx5/profile"


def add_unikey():
    """Enable English + Unikey, unless the user already has a profile."""
    path = profile_file()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(PROFILE)


def run(*cmd, check=True):
    """Run a command and return its stdout."""
    try:
        result = subprocess.run(cmd, text=True, stdout=subprocess.PIPE)
    except FileNotFoundError:
        raise SetupError(f"command not found: {cmd[0]}") from None
    if check and result.returncode:
        raise SetupError(f"command failed ({result.returncode}): {' '.join(cmd)}")
    return result.stdout.strip()


def installed(package):
    cmd = ["flatpak", "info", "--system", package]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def ibus_running():
    cmd = ["pgrep", "-x", "ibus-daemon"]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def stop_ibus():
    # `ibus exit` hangs on SteamOS, where systemd runs IBus as an autostart unit.
    run("systemctl", "--user", "stop", "app-ibus@autostart.service", check=False)


def keyboard_setting():
    return run("kreadconfig6", *KWIN_KEY)


def set_keyboard(value):
    if value:
        run("kwriteconfig6", "--notify", *KWIN_KEY, value)
    else:
        run("kwriteconfig6", "--notify", *KWIN_KEY, "--delete", "")


def find_launcher(exports=EXPORTS):
    """Find the Fcitx5 launcher that KDE accepts as a virtual keyboard."""
    for path in sorted(exports.glob(f"{FCITX}*.desktop")):
        lines = path.read_text(errors="replace").splitlines()
        if "X-KDE-Wayland-VirtualKeyboard=true" in lines:
            return str(path)
    return None


def install():
    missing = [p for p in PACKAGES if not installed(p)]
    path = state_file()
    # Keep the first record: a second install must not overwrite the original.
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        state = {"keyboard": keyboard_setting(), "added": missing}
        path.write_text(json.dumps(state, indent=2) + "\n")
    if missing:
        run("flatpak", "install", "--system", "-y", "flathub", *missing)
    add_unikey()
    if ibus_running():
        stop_ibus()
    launcher = find_launcher()
    if launcher:
        set_keyboard(launcher)
    print("\nInstalled. To finish:")
    print("1. Open System Settings > Keyboard > Virtual Keyboard,")
    print("   choose Fcitx 5 and click Apply. If it is already selected,")
    print("   log out and back in.")
    print("2. Press Ctrl+Space in Kate and type: tieengs Vieetj")
    print("Telex is the default. To use VNI, change Unikey's settings in")
    print("Fcitx5 Configuration.")


def uninstall():
    path = state_file()
    if not path.exists():
        raise SetupError("no saved setup found, so there is nothing to undo")
    state = json.loads(path.read_text())
    # Leave the setting alone if the user has since chosen something else.
    if FCITX in keyboard_setting():
        set_keyboard(state["keyboard"])
    # Add-ons go before the app they extend.
    remove = [p for p in reversed(PACKAGES) if p in state["added"] and installed(p)]
    if remove:
        run("flatpak", "uninstall", "--system", "-y", *remove)
    path.unlink()
    print("Undone. Log out and back in to restart IBus.")


def status():
    for package in PACKAGES:
        print(f"{package}: {'installed' if installed(package) else 'missing'}")
    print(f"KDE virtual keyboard: {keyboard_setting() or 'none'}")
    print(f"IBus: {'running (may conflict)' if ibus_running() else 'stopped'}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="unikey-deck", description=__doc__)
    parser.add_argument("action", choices=("install", "status", "uninstall"))
    args = parser.parse_args(argv)
    if Path("/.flatpak-info").exists():
        print("Run this in Konsole, not a sandboxed app's terminal.", file=sys.stderr)
        return 2
    try:
        {"install": install, "status": status, "uninstall": uninstall}[args.action]()
    except SetupError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
