# Windows 11 companion setup

This profile needs CleverSwitch on Windows as well: while the MX Keys is connected to the laptop, Linux cannot observe its Easy-Switch button.

## Security model

- Use the reviewed CleverSwitch release `v2.2.13` (source commit `2ff11aa`).
- Verify the release archive's SHA-256 value against the GitHub release page before extraction.
- Do not enable edge switching or hooks.
- Run as the normal Windows user, never as Administrator.
- Test manually before adding login startup.
- Keep the executable in a user-owned dedicated directory and do not add it to the global or user `PATH` unless needed.

## Checksum-first installation

1. Download `cleverswitch_windows_x64.zip` from release `v2.2.13` and note the published SHA-256 value from the same GitHub release.
2. In PowerShell, calculate the local value:

   ```powershell
   Get-FileHash "$HOME\Downloads\cleverswitch_windows_x64.zip" -Algorithm SHA256
   ```

3. Compare the complete value exactly. Stop on any difference.
4. Extract to:

   ```text
   %LOCALAPPDATA%\Programs\CleverSwitch-Hardened\
   ```

5. Do not run `install.bat`; it changes the user PATH and installs hidden startup immediately.
6. Create `%USERPROFILE%\.config\cleverswitch\config.yaml` with:

   ```yaml
   hooks: {}
   edge_switch:
     enabled: false
   logging:
     level: INFO
   ```

7. Start the executable manually from PowerShell and keep the window visible during the first bidirectional test.

## Test order

1. Confirm MX Keys and MX Master 3 use the same host mapping: Linux = 1, Windows = 2.
2. Start CleverSwitch manually on Linux and Windows.
3. Press MX Keys host 2 while connected to Linux; the mouse should follow to Windows.
4. Press MX Keys host 1 while connected to Windows; the mouse should follow to Linux.
5. Repeat several times with a short pause after each reconnect.
6. Inspect the Windows log under `%LOCALAPPDATA%\CleverSwitch\Logs\` for errors.

## Startup after acceptance

Only after the manual test succeeds, create a normal per-user Startup shortcut that directly launches the reviewed executable. Do not use Administrator privileges, a Windows service or a scheduled task. Record the exact executable path and release version so an update cannot silently replace the reviewed file.

## Removal

1. Delete the per-user Startup shortcut, if created.
2. Stop `cleverswitch.exe` from Task Manager.
3. Remove `%LOCALAPPDATA%\Programs\CleverSwitch-Hardened\`.
4. Optionally remove `%USERPROFILE%\.config\cleverswitch\` and `%LOCALAPPDATA%\CleverSwitch\Logs\` after retaining any diagnostic logs needed.
