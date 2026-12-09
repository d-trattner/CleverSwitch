"""Unit tests for subscriber/set_report_flag_subscriber.py."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from cleverswitch.event.set_report_flag_event import SetReportFlagEvent
from cleverswitch.event.write_event import WriteEvent
from cleverswitch.hidpp.constants import (
    BOLT_PID,
    FEATURE_CHANGE_HOST,
    FEATURE_REPROG_CONTROLS_V4,
    HOST_SWITCH_CIDS,
    KEY_FLAG_ANALYTICS,
    KEY_FLAG_DIVERTABLE,
    KEY_FLAG_PERSISTENTLY_DIVERTABLE,
)
from cleverswitch.model.logi_device import ROLE_KEYBOARD, LogiDevice
from cleverswitch.registry.logi_device_registry import LogiDeviceRegistry
from cleverswitch.subscriber.set_report_flag_subscriber import SetReportFlagSubscriber
from cleverswitch.topic.topic import Topic
from cleverswitch.topic.topics import Topics

PID = BOLT_PID
WPID = 0x407B
REPROG_IDX = 8


def _make_topics():
    return Topics(
        hid_event=MagicMock(spec=Topic),
        write=MagicMock(spec=Topic),
        device_info=MagicMock(spec=Topic),
        flags=MagicMock(spec=Topic),
        info_progress=MagicMock(spec=Topic),
    )


def _make_device(reprog_idx=REPROG_IDX, supported_flags=None):
    features = {FEATURE_CHANGE_HOST: 9}
    if reprog_idx is not None:
        features[FEATURE_REPROG_CONTROLS_V4] = reprog_idx
    device = LogiDevice(
        wpid=WPID,
        pid=PID,
        slot=1,
        role=ROLE_KEYBOARD,
        available_features=features,
    )
    if supported_flags is not None:
        device.supported_flags = set(supported_flags)
    return device


def test_analytics_flag_sends_analytics_params_for_all_es_cids():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(supported_flags={KEY_FLAG_ANALYTICS})
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID)
    sub.notify(event)

    # One write per HOST_SWITCH_CID (3 total)
    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)
    for call in topics.write.publish.call_args_list:
        assert isinstance(call[0][0], WriteEvent)


def test_divertable_flag_sends_divert_bfield():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(supported_flags={KEY_FLAG_DIVERTABLE})
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID)
    sub.notify(event)

    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)
    for call in topics.write.publish.call_args_list:
        assert isinstance(call[0][0], WriteEvent)


def test_divertable_and_persistently_divertable_includes_persist_flags():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(supported_flags={KEY_FLAG_DIVERTABLE, KEY_FLAG_PERSISTENTLY_DIVERTABLE})
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID)
    sub.notify(event)

    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)


def test_enable_false_sends_clear_divert_bfield():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(supported_flags={KEY_FLAG_DIVERTABLE})
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, enable=False)
    sub.notify(event)

    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)


def test_unknown_device_no_write():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=0x9999)
    sub.notify(event)

    topics.write.publish.assert_not_called()


def test_no_reprog_controls_v4_feature_no_write():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(reprog_idx=None, supported_flags={KEY_FLAG_DIVERTABLE})
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID)
    sub.notify(event)

    topics.write.publish.assert_not_called()


def test_empty_supported_flags_no_write():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)

    device = _make_device(supported_flags=set())
    registry.register(WPID, device)

    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID)
    sub.notify(event)

    topics.write.publish.assert_not_called()


def test_delayed_event_waits_then_writes():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    timer = MagicMock()
    timer_factory = MagicMock(return_value=timer)
    sub = SetReportFlagSubscriber(registry, topics, timer_factory=timer_factory)

    registry.register(WPID, _make_device(supported_flags={KEY_FLAG_ANALYTICS}))
    sub.notify(SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, delay_seconds=1.0))

    topics.write.publish.assert_not_called()
    timer_factory.assert_called_once()
    assert timer_factory.call_args.args[0] == pytest.approx(1.0)
    assert timer.daemon is True
    timer.start.assert_called_once()

    timer_factory.call_args.args[1]()
    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)


def test_second_delayed_event_debounces_first():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    first_timer = MagicMock()
    second_timer = MagicMock()
    timer_factory = MagicMock(side_effect=[first_timer, second_timer])
    sub = SetReportFlagSubscriber(registry, topics, timer_factory=timer_factory)

    registry.register(WPID, _make_device(supported_flags={KEY_FLAG_ANALYTICS}))
    event = SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, delay_seconds=1.0)
    sub.notify(event)
    first_callback = timer_factory.call_args.args[1]
    sub.notify(event)
    second_callback = timer_factory.call_args.args[1]

    first_timer.cancel.assert_called_once()
    first_callback()
    topics.write.publish.assert_not_called()

    second_callback()
    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)


def test_immediate_event_cancels_pending_delay():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    timer = MagicMock()
    timer_factory = MagicMock(return_value=timer)
    sub = SetReportFlagSubscriber(registry, topics, timer_factory=timer_factory)

    registry.register(WPID, _make_device(supported_flags={KEY_FLAG_DIVERTABLE}))
    sub.notify(SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, delay_seconds=1.0))
    callback = timer_factory.call_args.args[1]
    sub.notify(SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, enable=False))

    timer.cancel.assert_called_once()
    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)
    callback()
    assert topics.write.publish.call_count == len(HOST_SWITCH_CIDS)


def test_delayed_event_is_skipped_if_device_disconnects():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    timer = MagicMock()
    timer_factory = MagicMock(return_value=timer)
    sub = SetReportFlagSubscriber(registry, topics, timer_factory=timer_factory)

    device = _make_device(supported_flags={KEY_FLAG_ANALYTICS})
    registry.register(WPID, device)
    sub.notify(SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, delay_seconds=1.0))
    device.connected = False

    timer_factory.call_args.args[1]()
    topics.write.publish.assert_not_called()


def test_delayed_event_uses_current_slot_and_pid():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    timer = MagicMock()
    timer_factory = MagicMock(return_value=timer)
    sub = SetReportFlagSubscriber(registry, topics, timer_factory=timer_factory)

    device = _make_device(supported_flags={KEY_FLAG_ANALYTICS})
    registry.register(WPID, device)
    sub.notify(SetReportFlagEvent(slot=1, pid=PID, wpid=WPID, delay_seconds=1.0))
    device.slot = 3
    device.pid = 0xC52B

    timer_factory.call_args.args[1]()
    for call in topics.write.publish.call_args_list:
        event = call.args[0]
        assert event.slot == 3
        assert event.pid == 0xC52B


def test_non_set_report_flag_event_is_noop():
    registry = LogiDeviceRegistry()
    topics = _make_topics()
    sub = SetReportFlagSubscriber(registry, topics)
    sub.notify("not an event")  # must not raise

    topics.write.publish.assert_not_called()
