from shop import reports


def test_report_path_is_never_passed_to_a_shell(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        seen["shell"] = kwargs.get("shell", False)

    monkeypatch.setattr(reports.subprocess, "run", fake_run)
    reports.compress_report("out.csv; touch /tmp/pwned")
    assert isinstance(seen["cmd"], list)
    assert not seen["shell"]
