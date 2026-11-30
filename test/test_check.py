"""Proste testy dla scripts/check.py (uruchom: pytest)."""

import subprocess
import sys
from pathlib import Path

from scripts import check

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check.py"


def test_build_steps_check_mode():
    steps = {s.name: s.cmd for s in check.build_steps(fix=False)}
    assert "--check" in steps["ruff format"]
    assert "--fix" not in steps["ruff check"]
    assert "-check" in steps["terraform fmt"]


def test_build_steps_fix_mode():
    steps = {s.name: s.cmd for s in check.build_steps(fix=True)}
    assert "--fix" in steps["ruff check"]
    assert "--check" not in steps["ruff format"]
    assert "-check" not in steps["terraform fmt"]


def test_run_skips_missing_tool(capsys):
    step = check.Step("fake", "ruff", ["x"], "narzedzie-ktorego-nie-ma-xyz")
    assert check.run(step) is True
    assert "SKIP" in capsys.readouterr().out


def test_help_exits_zero():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "--fix" in result.stdout


def test_build_steps_exact_commands():
    steps = check.build_steps(fix=False)
    assert [(s.name, s.group, s.cmd, s.tool) for s in steps if s.group == "ruff"] == [
        ("ruff check", "ruff", ["ruff", "check", "scripts"], "ruff"),
        ("ruff format", "ruff", ["ruff", "format", "scripts", "--check"], "ruff"),
    ]
    tf = next(s for s in steps if s.name == "terraform fmt")
    assert tf.cmd == ["terraform", "fmt", "-recursive", "-check", "-diff"]
    assert (tf.group, tf.tool) == ("terraform", "terraform")


def test_build_steps_fix_exact_commands():
    cmds = {s.name: s.cmd for s in check.build_steps(fix=True)}
    assert cmds["ruff check"] == ["ruff", "check", "scripts", "--fix"]
    assert cmds["ruff format"] == ["ruff", "format", "scripts"]
    assert cmds["terraform fmt"] == ["terraform", "fmt", "-recursive"]


def test_validate_step_only_after_init(tmp_path, monkeypatch):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    assert "terraform validate" not in [s.name for s in check.build_steps(fix=False)]
    (tmp_path / ".terraform").mkdir()
    validate = next(s for s in check.build_steps(fix=False) if s.name == "terraform validate")
    assert validate.cmd == ["terraform", "validate"]
    assert (validate.group, validate.tool) == ("terraform", "terraform")


def _fake_run(returncode, stdout="", stderr=""):
    calls = []

    def fake(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)

    return fake, calls


def test_run_success(monkeypatch, capsys):
    fake, calls = _fake_run(0, stdout="szum")
    monkeypatch.setattr(check.shutil, "which", lambda tool: "/usr/bin/" + tool)
    monkeypatch.setattr(check.subprocess, "run", fake)
    step = check.Step("ruff check", "ruff", ["ruff", "check"], "ruff")
    assert check.run(step) is True
    assert capsys.readouterr().out == "OK    ruff check\n"
    cmd, kwargs = calls[0]
    assert cmd == ["ruff", "check"]
    assert kwargs == {"cwd": check.ROOT, "capture_output": True, "text": True}


def test_run_failure_prints_output(monkeypatch, capsys):
    fake, _ = _fake_run(1, stdout="wyjscie\n", stderr="blad\n")
    monkeypatch.setattr(check.shutil, "which", lambda tool: "/usr/bin/" + tool)
    monkeypatch.setattr(check.subprocess, "run", fake)
    step = check.Step("ruff check", "ruff", ["ruff", "check"], "ruff")
    assert check.run(step) is False
    assert capsys.readouterr().out == "FAIL  ruff check\nwyjscie\nblad\n"


def test_run_skip_message(capsys):
    step = check.Step("fake", "ruff", ["x"], "narzedzie-ktorego-nie-ma-xyz")
    check.run(step)
    out = capsys.readouterr().out
    assert out == "SKIP  fake: brak 'narzedzie-ktorego-nie-ma-xyz' w PATH\n"


def _patch_main(monkeypatch, argv, results):
    steps = [
        check.Step("a", "ruff", ["a"], "a"),
        check.Step("b", "terraform", ["b"], "b"),
    ]
    seen = []

    def fake_build_steps(fix):
        seen.append(fix)
        return steps

    monkeypatch.setattr(sys, "argv", ["check.py", *argv])
    monkeypatch.setattr(check, "build_steps", fake_build_steps)

    def fake_run(step):
        seen.append(step.name)
        return results[step.name]

    monkeypatch.setattr(check, "run", fake_run)
    return seen


def test_main_all_ok(monkeypatch, capsys):
    seen = _patch_main(monkeypatch, [], {"a": True, "b": True})
    assert check.main() == 0
    assert seen == [False, "a", "b"]
    assert capsys.readouterr().out.endswith("\nWszystko OK.\n")


def test_main_reports_failures(monkeypatch, capsys):
    _patch_main(monkeypatch, [], {"a": False, "b": False})
    assert check.main() == 1
    assert "\nNiepowodzenia: a, b\n" in capsys.readouterr().out


def test_main_fix_and_skip(monkeypatch):
    seen = _patch_main(monkeypatch, ["--fix", "--skip", "ruff"], {"b": True})
    assert check.main() == 0
    assert seen == [True, "b"]


def test_main_rejects_unknown_skip(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["check.py", "--skip", "nope"])
    try:
        check.main()
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("oczekiwano SystemExit")
