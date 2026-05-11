from datetime import datetime, timedelta, timezone

from src.core.live_scan import LiveScanController


def test_live_scan_waits_for_stable_frames_before_auto_register() -> None:
    controller = LiveScanController(threshold=0.6, stable_frames_required=3, cooldown_seconds=3.0)
    now = datetime(2026, 5, 11, 12, 0, tzinfo=timezone.utc)

    first = controller.evaluate("BRA 1", 0.75, catalog_match=True, now=now)
    second = controller.evaluate("BRA 1", 0.75, catalog_match=True, now=now + timedelta(milliseconds=200))
    third = controller.evaluate("BRA 1", 0.75, catalog_match=True, now=now + timedelta(milliseconds=400))

    assert not first.should_auto_register
    assert not second.should_auto_register
    assert third.should_auto_register


def test_live_scan_does_not_auto_register_below_threshold() -> None:
    controller = LiveScanController(threshold=0.6, stable_frames_required=2, cooldown_seconds=3.0)
    now = datetime(2026, 5, 11, 12, 0, tzinfo=timezone.utc)

    first = controller.evaluate("BRA 1", 0.45, catalog_match=True, now=now)
    second = controller.evaluate("BRA 1", 0.45, catalog_match=True, now=now + timedelta(milliseconds=200))

    assert first.status == "manual_review"
    assert second.status == "manual_review"
    assert not second.should_auto_register


def test_live_scan_applies_same_code_cooldown_after_registration() -> None:
    controller = LiveScanController(threshold=0.6, stable_frames_required=1, cooldown_seconds=3.0)
    now = datetime(2026, 5, 11, 12, 0, tzinfo=timezone.utc)

    ready = controller.evaluate("BRA 1", 0.8, catalog_match=True, now=now)
    assert ready.should_auto_register

    controller.mark_registered("BRA 1", now=now)
    cooldown = controller.evaluate("BRA 1", 0.8, catalog_match=True, now=now + timedelta(seconds=1))

    assert cooldown.status == "cooldown"
    assert cooldown.cooldown_seconds_remaining > 0
    assert not cooldown.should_auto_register


def test_live_scan_allows_same_code_after_cooldown() -> None:
    controller = LiveScanController(threshold=0.6, stable_frames_required=1, cooldown_seconds=3.0)
    now = datetime(2026, 5, 11, 12, 0, tzinfo=timezone.utc)

    controller.evaluate("BRA 1", 0.8, catalog_match=True, now=now)
    controller.mark_registered("BRA 1", now=now)

    ready_again = controller.evaluate("BRA 1", 0.8, catalog_match=True, now=now + timedelta(seconds=4))

    assert ready_again.status == "ready"
    assert ready_again.should_auto_register
