import os

import host_core


def test_atomic_write_retries_a_transient_sharing_violation(tmp_path, monkeypatch):
    fs = host_core.FileSystem(tmp_path)
    target = tmp_path / "record.md"
    replace = os.replace
    calls = {"count": 0}

    def flaky_replace(source, destination):
        calls["count"] += 1
        if calls["count"] == 1:
            raise PermissionError("transient sharing violation")
        return replace(source, destination)

    monkeypatch.setattr(host_core.os, "replace", flaky_replace)
    fs.write_text_atomic(target, "content\n")

    assert target.read_text(encoding="utf-8") == "content\n"
    assert calls["count"] == 2
