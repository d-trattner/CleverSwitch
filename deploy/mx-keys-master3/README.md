# Hardened MX Keys / MX Master 3 profile

Opt-in deployment profile for Daniel's MX Keys and mouse across the exact Logitech Unifying (`046d:c52b`) and Bolt (`046d:c548`) receivers. It intentionally avoids the generic udev rule and all edge-switch functionality.

## Linux

`install-linux.sh` installs the current checked-out source with pipx, an exact receiver-only udev rule, an explicit no-hooks/no-edge configuration, and a hardened systemd user unit. It installs but does not start or enable the service; receiver replug and a manual test come first.

Run only after reviewing the diff and prerequisites:

```bash
./deploy/mx-keys-master3/install-linux.sh
```

## Windows 11

Follow [`WINDOWS.md`](WINDOWS.md). The Windows companion is required for the switch back from the laptop to Linux.

## Threat boundaries

- No `/dev/input` access
- No network address families in the Linux service
- No hooks
- No edge switching
- No direct Bluetooth or unlisted Logitech receiver support in the Linux ACL
- No automatic overwrite of existing config, service or udev policy
