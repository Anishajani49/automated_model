from app import runner


def test_runner_does_three_checks(capsys):
    runner.main(max_cycles=3, wait_seconds=0)
    printed = capsys.readouterr().out
    assert printed.count("Checking the NSE feed") == 3


def test_one_failed_check_does_not_stop_the_runner(capsys, monkeypatch):
    calls = []

    def sometimes_fails():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("NSE did not answer")

    monkeypatch.setattr(runner, "run_one_check", sometimes_fails)
    runner.main(max_cycles=2, wait_seconds=0)
    printed = capsys.readouterr().out
    assert len(calls) == 2
    assert "This check failed" in printed
