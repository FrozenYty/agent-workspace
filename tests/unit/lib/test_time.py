import re

import pytest

from tools import lib

STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")


def test_now_stamp_is_one_rfc3339_form():
    stamp = lib.now_stamp()
    assert STAMP.match(stamp)
    assert lib.parse_stamp(stamp).tzinfo is not None
    assert "." not in stamp


def test_parse_stamp_accepts_utc_offset_and_legacy_fraction():
    utc = lib.parse_stamp("2026-12-14T09:59:37Z")
    offset = lib.parse_stamp("2026-12-14T17:59:37+08:00")
    legacy = lib.parse_stamp("2026-12-14T17:59:37.004942+08:00")
    assert utc == offset
    assert legacy.replace(microsecond=0) == offset


@pytest.mark.parametrize(
    "value",
    [
        "2026-12-14 17:59:37+08:00",
        "2026-12-14T17:59+08:00",
        "2026-12-14T17:59:37",
        "2026-12-14",
        "",
    ],
)
def test_parse_stamp_rejects_non_timestamps(value):
    with pytest.raises(lib.UsageError):
        lib.parse_stamp(value)


def test_view_stamp_is_local_and_keeps_seconds():
    rendered = lib.view_stamp("2026-12-14T09:59:37Z")
    assert STAMP.match(rendered)
    assert "." not in rendered
    assert lib.parse_stamp(rendered) == lib.parse_stamp("2026-12-14T09:59:37Z")


def test_view_id_stamp_converts_the_id_utc_stamp():
    assert lib.view_id_stamp("TSK20261214T095524ZAAAA") == lib.view_stamp("2026-12-14T09:55:24Z")


def test_stamp_sort_key_orders_instants_and_puts_invalid_last():
    early = lib.stamp_sort_key("2026-12-14T09:59:37Z")
    same = lib.stamp_sort_key("2026-12-14T17:59:37+08:00")
    late = lib.stamp_sort_key("2026-12-14T10:00:00Z")
    missing = lib.stamp_sort_key(None)
    malformed = lib.stamp_sort_key("not-a-time")
    assert early == same
    assert early < late < missing
    assert missing[0] == malformed[0] == 1


def test_date_of_uses_the_local_date():
    value = "2026-12-14T09:59:37Z"
    assert lib.date_of(value) == lib.parse_stamp(value).astimezone().date().isoformat()
    assert lib.date_of("not-a-time") is None
