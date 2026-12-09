"""Platform-specific prerequisite checks and guidance."""

from __future__ import annotations

import logging
import os

from ..util.util import SYSTEM_LINUX, SYSTEM_MACOS, get_system

log = logging.getLogger(__name__)

_SYSTEM = get_system()
_LINUX_UDEV_RULE_NAMES = (
    "42-cleverswitch.rules",
    "42-cleverswitch-mx-receivers.rules",
)


def check() -> None:
    """Run platform-specific checks and log actionable warnings."""
    if _SYSTEM == SYSTEM_LINUX:
        _check_linux()
    elif _SYSTEM == SYSTEM_MACOS:
        _check_macos()
    # Windows needs no special setup


def _check_linux() -> None:
    """Warn if udev rules are not installed."""
    udev_dirs = [
        "/etc/udev/rules.d",
        "/run/udev/rules.d",
        "/lib/udev/rules.d",
    ]
    for d in udev_dirs:
        for rule_name in _LINUX_UDEV_RULE_NAMES:
            rule_path = os.path.join(d, rule_name)
            if os.path.exists(rule_path):
                log.debug(f"udev rule found at {rule_path}")
                return

    log.warning(
        "udev rule not found — you may get a PermissionError when opening the receiver.\n"
        "  To fix:\n"
        "    sudo cp rules.d/42-cleverswitch.rules /etc/udev/rules.d/\n"
        "    sudo udevadm control --reload-rules && sudo udevadm trigger\n"
        "  Then unplug and replug the Bolt/Unifying receiver."
    )


def _check_macos() -> None:
    log.info(
        "macOS: if CleverSwitch cannot open the receiver, grant Input Monitoring permission:\n"
        "  System Settings → Privacy & Security → Input Monitoring → add this terminal / app"
    )
