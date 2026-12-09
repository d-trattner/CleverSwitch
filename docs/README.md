# CleverSwitch documentation

| I want to… | Read |
|---|---|
| Install, update, start at login or uninstall | [Installation](installation.md) |
| Deploy the hardened MX Keys / MX Master 3 fork profile | [Hardened deployment](../deploy/mx-keys-master3/README.md) |
| Configure hooks, logging, edge switch or the cache | [Configuration](configuration.md) |
| Switch hosts by moving the cursor to a screen edge | [Edge switch](features/edge-switch.md) |
| Run a command on switch, connect or disconnect | [Hooks](features/hooks.md) |
| Find the log file or turn on debug output | [Logging](features/logging.md) |
| Fix a problem | [Troubleshooting](troubleshooting.md) |

The [README](../README.md) is the feature overview and quick start.

## For contributors

How the daemon works internally is documented under [`architecture/`](https://github.com/MikalaiBarysevich/CleverSwitch/tree/main/docs/architecture/): topics and subscribers, device lifecycle, info tasks, transports, logging internals and edge-switch backends. The fork-specific security design is documented in [`architecture/hardened-mx-deployment.md`](architecture/hardened-mx-deployment.md). Read only the page for the subsystem you are changing.
