import logging
import struct
import threading
from collections.abc import Callable

from ..event.set_report_flag_event import SetReportFlagEvent
from ..event.write_event import WriteEvent
from ..hidpp.constants import (
    ANALYTICS_BYTE9,
    FEATURE_REPROG_CONTROLS_V4,
    KEY_FLAG_ANALYTICS,
    KEY_FLAG_DIVERTABLE,
    KEY_FLAG_PERSISTENTLY_DIVERTABLE,
    MAP_FLAG_DIVERTED,
    MAP_FLAG_PERSISTENTLY_DIVERTED,
    SW_ID_DIVERT,
)
from ..hidpp.protocol import build_msg
from ..registry.logi_device_registry import LogiDeviceRegistry
from ..subscriber.subscriber import Subscriber
from ..topic.topics import Topics

log = logging.getLogger(__name__)

TimerFactory = Callable[[float, Callable[[], None]], threading.Timer]


class SetReportFlagSubscriber(Subscriber):
    def __init__(
        self,
        device_registry: LogiDeviceRegistry,
        topics: Topics,
        timer_factory: TimerFactory = threading.Timer,
    ):
        self._device_registry = device_registry
        self._topics = topics
        self._timer_factory = timer_factory
        self._pending: dict[int, threading.Timer] = {}
        self._pending_lock = threading.Lock()
        topics.flags.subscribe(self)

    def notify(self, event) -> None:
        if not isinstance(event, SetReportFlagEvent):
            return

        if event.delay_seconds > 0:
            self._schedule(event)
            return

        self._cancel_pending(event.wpid)
        self._apply(event)

    def _schedule(self, event: SetReportFlagEvent) -> None:
        timer: threading.Timer

        def run() -> None:
            with self._pending_lock:
                if self._pending.get(event.wpid) is not timer:
                    return
                self._pending.pop(event.wpid, None)
            self._apply(event, require_connected=True)

        timer = self._timer_factory(event.delay_seconds, run)
        timer.daemon = True

        with self._pending_lock:
            previous = self._pending.get(event.wpid)
            self._pending[event.wpid] = timer

        if previous is not None:
            previous.cancel()

        log.debug(f"Deferring report-flag setup for wpid=0x{event.wpid:04X} by {event.delay_seconds:.1f}s")
        timer.start()

    def _cancel_pending(self, wpid: int) -> None:
        with self._pending_lock:
            timer = self._pending.pop(wpid, None)
        if timer is not None:
            timer.cancel()

    def _apply(self, event: SetReportFlagEvent, *, require_connected: bool = False) -> None:
        device = self._device_registry.get_by_wpid(event.wpid)
        if device is None:
            log.warning(f"device wpid=0x{event.wpid:04X} not found")
            return
        if require_connected and not device.connected:
            log.debug(f"Skipping deferred report-flag setup for disconnected wpid=0x{event.wpid:04X}")
            return

        reprog_idx = device.available_features.get(FEATURE_REPROG_CONTROLS_V4)
        if reprog_idx is None:
            log.warning(f"wpid=0x{event.wpid:04X} has no REPROG_CONTROLS_V4")
            return

        if not device.supported_flags & {KEY_FLAG_ANALYTICS, KEY_FLAG_DIVERTABLE}:
            log.warning(f"wpid=0x{event.wpid:04X} has no reprog flags")
            return

        for cid in event.cids:
            if KEY_FLAG_ANALYTICS in device.supported_flags:
                params = struct.pack("!HBHB", cid, 0x00, 0x0000, ANALYTICS_BYTE9)
            else:
                # Temporary divert: valid + action
                if event.enable:
                    bfield = MAP_FLAG_DIVERTED << 1 | MAP_FLAG_DIVERTED
                else:
                    bfield = MAP_FLAG_DIVERTED << 1
                # Persistent divert if the CID supports it
                if KEY_FLAG_PERSISTENTLY_DIVERTABLE in device.supported_flags:
                    bfield |= MAP_FLAG_PERSISTENTLY_DIVERTED << 1
                    if event.enable:
                        bfield |= MAP_FLAG_PERSISTENTLY_DIVERTED
                params = struct.pack("!HBH", cid, bfield, 0)

            request_id = (reprog_idx << 8) | 0x30 | SW_ID_DIVERT
            msg = build_msg(device.slot, request_id, params)
            self._topics.write.publish(WriteEvent(slot=device.slot, pid=device.pid, hid_message=msg))
            action = (
                "Enabling analytics for"
                if KEY_FLAG_ANALYTICS in device.supported_flags
                else ("Setting divert" if event.enable else "Unsetting divert")
            )
            log.debug(f"{action} CID 0x{cid:04X} on wpid=0x{event.wpid:04X}")
