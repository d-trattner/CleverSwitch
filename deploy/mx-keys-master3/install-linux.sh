#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

PROFILE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "$PROFILE_DIR/../.." && pwd)"
RULE_SRC="$PROFILE_DIR/42-cleverswitch-mx-receivers.rules"
RULE_DST=/etc/udev/rules.d/42-cleverswitch-mx-receivers.rules
OLD_RULE_DST=/etc/udev/rules.d/42-cleverswitch-mx-unifying.rules
CONFIG_SRC="$PROFILE_DIR/config.yaml"
CONFIG_DST="${XDG_CONFIG_HOME:-$HOME/.config}/cleverswitch/config.yaml"
UNIT_SRC="$PROFILE_DIR/cleverswitch-hardened.service"
UNIT_DST="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/cleverswitch.service"

info() { printf '\033[1;34m==> %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m==> %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31mFEHLER: %s\033[0m\n' "$*" >&2; exit 1; }

[[ -t 0 && -t 1 ]] || fail 'Ein interaktives Terminal ist erforderlich.'
for tool in cmp install lsusb python3 sed systemctl systemd-analyze udevadm; do
  command -v "$tool" >/dev/null || fail "Programm fehlt: $tool"
done
command -v pipx >/dev/null || fail 'pipx fehlt. Noch nichts installieren; zuerst python-pipx kontrolliert bereitstellen.'
lsusb -d 046d:c52b >/dev/null || fail 'Der erwartete Logitech-Unifying-Receiver 046d:c52b wurde nicht gefunden.'
lsusb -d 046d:c548 >/dev/null || fail 'Der erwartete Logitech-Bolt-Receiver 046d:c548 wurde nicht gefunden.'

# A broad upstream/AUR rule would override the purpose of this profile.
for broad in \
  /etc/udev/rules.d/42-cleverswitch.rules \
  /usr/lib/udev/rules.d/42-cleverswitch.rules \
  /lib/udev/rules.d/42-cleverswitch.rules; do
  [[ ! -e "$broad" ]] || fail "Breite CleverSwitch-Regel gefunden: $broad. Vor Installation gesondert pruefen/entfernen."
done

for required in "$RULE_SRC" "$CONFIG_SRC" "$UNIT_SRC"; do
  [[ -f "$required" ]] || fail "Profildatei fehlt: $required"
done

info 'Installiere den geprueften Fork per pipx im Benutzerkonto ...'
pipx install --force --python "$(command -v python3)" "$PROJECT_DIR"
if [[ -x "$HOME/.local/bin/cleverswitch" ]]; then
  BINARY="$HOME/.local/bin/cleverswitch"
else
  BINARY="$(command -v cleverswitch || true)"
fi
[[ -n "$BINARY" && -x "$BINARY" ]] || fail 'CleverSwitch wurde installiert, aber das ausfuehrbare Programm wurde nicht gefunden.'
"$BINARY" --version

info 'Pruefe und installiere die explizite Konfiguration ...'
if [[ -e "$CONFIG_DST" ]] && ! cmp -s "$CONFIG_SRC" "$CONFIG_DST"; then
  fail "Bestehende abweichende Konfiguration wird nicht ueberschrieben: $CONFIG_DST"
fi
install -d -m 0700 "$(dirname "$CONFIG_DST")" "$HOME/.local/state/cleverswitch"
install -m 0600 "$CONFIG_SRC" "$CONFIG_DST"

info 'Erzeuge und pruefe den gehaerteten Benutzerdienst ...'
install -d -m 0700 "$(dirname "$UNIT_DST")"
TMP_UNIT="$(mktemp --suffix=.service)"
trap 'rm -f "$TMP_UNIT"' EXIT
sed "s|^ExecStart=.*|ExecStart=$BINARY --config %h/.config/cleverswitch/config.yaml|" "$UNIT_SRC" > "$TMP_UNIT"
systemd-analyze --user verify "$TMP_UNIT"
if [[ -e "$UNIT_DST" ]] && ! cmp -s "$TMP_UNIT" "$UNIT_DST"; then
  grep -q '^Description=Hardened CleverSwitch for MX Keys and MX Master 3$' "$UNIT_DST" \
    || fail "Bestehender fremder Dienst wird nicht ueberschrieben: $UNIT_DST"
  info 'Aktualisiere den bereits installierten gehaerteten Benutzerdienst.'
fi
install -m 0644 "$TMP_UNIT" "$UNIT_DST"
systemctl --user daemon-reload

info 'Installiere die eng begrenzte udev-Regel (sudo-Abfrage folgt) ...'
if [[ -e "$RULE_DST" ]] && ! sudo cmp -s "$RULE_SRC" "$RULE_DST"; then
  fail "Bestehende abweichende Regel wird nicht ueberschrieben: $RULE_DST"
fi
sudo install -m 0644 -o root -g root "$RULE_SRC" "$RULE_DST"
if [[ -e "$OLD_RULE_DST" ]]; then
  sudo grep -q 'Hardened CleverSwitch profile for Logitech MX Keys + MX Master 3' "$OLD_RULE_DST" \
    || fail "Unerwartete alte Regel wird nicht entfernt: $OLD_RULE_DST"
  sudo rm -f -- "$OLD_RULE_DST"
fi
sudo udevadm control --reload-rules

printf '\n'
ok 'Profil installiert, aber noch nicht gestartet.'
printf '%s\n' \
  '1. Unifying- und Bolt-Receiver einmal abziehen und wieder einstecken.' \
  '2. Danach manuell testen:' \
  '   systemctl --user start cleverswitch.service' \
  '   journalctl --user -u cleverswitch.service -f' \
  '3. Erst nach erfolgreichem Test dauerhaft aktivieren:' \
  '   systemctl --user enable cleverswitch.service'
