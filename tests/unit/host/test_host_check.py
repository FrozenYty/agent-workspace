from tools.host import host_core


def test_host_check_reports_a_probe_that_cannot_be_cleaned(tmp_path, monkeypatch):
    host = host_core.Host(tmp_path)
    monkeypatch.setattr(host_core.shutil, "rmtree", lambda *args, **kwargs: None)

    results = host.check()

    cleanup = [result for result in results if result.operation == "fs.cleanup"]
    assert cleanup
    assert all(result.status == "fail" for result in cleanup)
    cache = tmp_path / "tmp" / "cache" / "host"
    assert any(cache.iterdir())
