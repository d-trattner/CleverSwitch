# Hardened MX Keys / MX Master 3 deployment profile

## Scope

This fork carries an opt-in deployment profile for one known setup:

- Logitech MX Keys
- Logitech MX Master 3
- Logitech Unifying receiver `046d:c52b` for the MX Keys
- Logitech Bolt receiver `046d:c548` for the active mouse
- Linux desktop plus Windows 11 laptop
- physical Easy-Switch buttons only

The profile does not change CleverSwitch's HID++ implementation or generic upstream installation path. It provides separate deployment files under `deploy/mx-keys-master3/` so upstream updates remain easy to merge.

## Security goals

1. Grant the seated Linux user access only to `hidraw` interfaces belonging to the two known Logitech receivers.
2. Do not grant direct `/dev/input/event*` access and therefore do not enable KDE/Hyprland edge switching.
3. Run CleverSwitch as an unprivileged user with a systemd sandbox.
4. Keep hooks and edge switching explicitly disabled.
5. Keep writable application data under `~/.local/state/cleverswitch`; treat configuration as read-only during service execution.
6. Make installation fail closed when a broader CleverSwitch udev rule is already active.
7. Keep Windows deployment per-user and verify the downloaded release checksum before execution.

## Linux data flow

```text
MX Keys Easy-Switch notification
  -> Unifying receiver 046d:c52b hidraw interface
  -> unprivileged CleverSwitch user service
  -> HID++ CHANGE_HOST command
  -> Bolt receiver 046d:c548
  -> active mouse switches to the same host
```

No `/dev/input` event stream, network socket, hook command or edge detector is needed.

## Deployment files

- `42-cleverswitch-mx-receivers.rules`: exact USB VID/PID matches for Unifying and Bolt; `hidraw` only.
- `config.yaml`: no hooks, no edge switching, state-only cache/log paths.
- `cleverswitch-hardened.service`: user service with filesystem, privilege and address-family restrictions.
- `install-linux.sh`: source install plus guarded profile deployment.
- `WINDOWS.md`: checksum-first Windows 11 procedure without mandatory PATH changes.

## Deliberate limitations

- Direct Bluetooth control is not allowed by the Linux udev profile.
- Edge switching is unsupported.
- Changing the receiver requires reviewing and updating the exact udev match.
- The service keeps access to host devices because CleverSwitch must open the receiver's `hidraw` nodes; `PrivateDevices=yes` cannot be used.
- `AF_UNIX` is retained for local desktop/session communication and `AF_NETLINK` for Linux hotplug events. Internet address families are not available to the service.

## Validation

Before enabling autostart:

1. Confirm the receivers are exactly `046d:c52b` and `046d:c548`.
2. Verify no generic CleverSwitch rule exists in `/etc/udev/rules.d` or `/usr/lib/udev/rules.d`.
3. Run `systemd-analyze --user verify` on the generated unit.
4. Replug the receiver and confirm the active user receives an ACL only on the matching Logitech receiver `hidraw` nodes.
5. Start CleverSwitch manually and test channel 1 -> 2 and 2 -> 1 with matching software on Windows.
6. Enable autostart only after both directions work.
