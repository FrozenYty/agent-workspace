from datetime import datetime, timezone

import pytest

from tools import lib

FIXED = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)


def write_record(directory, value: str) -> None:
    (directory / f"{value}.md").write_text("# record\n", encoding="utf-8")


def test_suffix_roundtrip_and_lexicographic_order():
    for value in (0, 1, 31, 32, 1024, lib.SUFFIX_MAX):
        assert lib.suffix_value(lib.suffix_text(value)) == value
    assert lib.suffix_text(0) == "0000"
    assert lib.suffix_text(lib.SUFFIX_MAX) == "ZZZZ"
    values = [1, 2, 31, 32, 1024, lib.SUFFIX_MAX]
    ordered = sorted(values, key=lib.suffix_text)
    assert ordered == values


def test_new_id_first_suffix_stays_inside_the_window(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    value = lib.new_id("TSK", 3, tmp_path)
    suffix = lib.id_suffix(value)
    assert suffix is not None
    assert lib.suffix_value(suffix) < lib.SUFFIX_WINDOW


def test_new_id_is_strictly_ordered_within_a_second(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    previous = -1
    first = None
    for _ in range(120):
        value = lib.new_id("TSK", 3, tmp_path)
        suffix = lib.id_suffix(value)
        assert suffix is not None
        current = lib.suffix_value(suffix)
        assert current > previous
        if first is None:
            first = current
            assert first < lib.SUFFIX_WINDOW
        else:
            assert current <= previous + lib.SUFFIX_WINDOW
        previous = current
        write_record(tmp_path, value)
    assert len(list(tmp_path.iterdir())) == 120


def test_new_id_respects_an_existing_maximum(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    existing = "TSK20260101T000000Z0ABC"
    write_record(tmp_path, existing)
    value = lib.new_id("TSK", 3, tmp_path)
    suffix = lib.id_suffix(value)
    assert suffix is not None
    assert lib.suffix_value(suffix) > lib.suffix_value("0ABC")


def test_new_id_reports_suffix_exhaustion(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    write_record(tmp_path, "TSK20260101T000000ZZZZZ")
    with pytest.raises(lib.WorkspaceError, match="exhausted"):
        lib.new_id("TSK", 3, tmp_path)


def test_new_id_keeps_the_highest_stamp_after_a_clock_regression(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    write_record(tmp_path, "TSK20260102T000000Z0000")
    value = lib.new_id("TSK", 3, tmp_path)
    assert lib.id_timestamp(value) == "20260102T000000Z"
    suffix = lib.id_suffix(value)
    assert suffix is not None
    assert lib.suffix_value(suffix) > 0


def test_id_allocator_reserves_candidates_before_files_exist(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    allocator = lib.IdAllocator(tmp_path)
    values = [allocator.next("TSK", 3) for _ in range(40)]
    suffixes = [lib.suffix_value(lib.id_suffix(value) or "") for value in values]
    assert suffixes == sorted(suffixes)
    assert len(set(values)) == 40
    assert not list(tmp_path.iterdir())


def test_new_id_window_is_capped_by_the_suffix_maximum(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    write_record(tmp_path, f"TSK20260101T000000Z{lib.suffix_text(lib.SUFFIX_MAX - 2)}")
    value = lib.new_id("TSK", 3, tmp_path)
    suffix = lib.id_suffix(value)
    assert suffix is not None
    assert lib.suffix_value(suffix) <= lib.SUFFIX_MAX


def test_new_id_random_window_edges(monkeypatch, tmp_path):
    monkeypatch.setattr(lib, "now_utc", lambda: FIXED)
    write_record(tmp_path, "TSK20260101T000000Z0000")
    monkeypatch.setattr(lib.secrets, "randbelow", lambda _n: 0)
    low = lib.new_id("TSK", 3, tmp_path)
    assert lib.suffix_value(lib.id_suffix(low) or "") == 1

    monkeypatch.setattr(lib.secrets, "randbelow", lambda n: n - 1)
    high = lib.new_id("TSK", 3, tmp_path)
    assert lib.suffix_value(lib.id_suffix(high) or "") == lib.SUFFIX_WINDOW


def test_suffix_rejects_non_crockford_and_out_of_range():
    with pytest.raises(lib.UsageError):
        lib.suffix_value("I000")
    with pytest.raises(lib.UsageError):
        lib.suffix_value("000")
    with pytest.raises(lib.UsageError):
        lib.suffix_text(-1)
    with pytest.raises(lib.UsageError):
        lib.suffix_text(lib.SUFFIX_MAX + 1)
    assert lib.id_suffix("not-an-id") is None
