# Unikey for Deck

Vietnamese typing for Steam Deck, built on Fcitx5 and its Unikey engine.
Early development: only the setup tool exists, for Desktop Mode.

## Install

1. In Desktop Mode, open **Konsole** and run:

   ```bash
   git clone https://github.com/PhinDaHuman/unikey-deck.git ~/unikey-deck
   cd ~/unikey-deck
   python3 -m unikey_deck install
   ```

2. Check that **Fcitx 5** is selected in **System Settings > Keyboard >
   Virtual Keyboard**.
3. Open Kate, press `Ctrl+Space`, and type `tieengs Vieetj`. You should get
   `tiếng Việt`.

Telex is the default. For VNI, change Unikey's settings in Fcitx5 Configuration.

**Not working?** Restart the app you are typing in, then run
`python3 -m unikey_deck status`. If IBus is running (it returns at each login),
run `install` again.

**Uninstall:** `cd ~/unikey-deck && python3 -m unikey_deck uninstall`

## Test

```bash
python3 -m unittest
```

The tests use a fake system and change nothing.

## Roadmap

- [ ] Setup: fix Chrome, VS Code and Steam; handle IBus after login
- [ ] Control panel (Python and Qt): Telex/VNI, shortcut, on/off
- [ ] Extras: macros, per-app on/off, TCVN3 and VNI encoding converter
- [ ] Gaming Mode: SteamOS has an `ibus-gamescope` service, so try `ibus-unikey` from the home folder, then a Decky plugin if needed
- [ ] Release as a Flatpak
