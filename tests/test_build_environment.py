import pytest

import build_environment
from build_environment import validate_python


def test_reviewed_python_releases_are_accepted():
    validate_python((3, 12, 10))
    validate_python((3, 14, 11))
    validate_python((3, 14, 12))


def test_old_and_unreviewed_python_releases_are_refused():
    for value in ((3, 12, 9), (3, 12, 16), (3, 14, 2), (3, 13, 7), (3, 15, 0)):
        with pytest.raises(ValueError):
            validate_python(value)


def test_legacy_build_reports_security_warning(monkeypatch, capsys):
    monkeypatch.setattr(build_environment.sys, "argv", ["build_environment.py"])
    monkeypatch.setattr(build_environment.sys, "version_info", (3, 12, 10))
    monkeypatch.setattr(
        build_environment, "environment_record", lambda: {"python": "3.12.10"}
    )
    build_environment.main()
    captured = capsys.readouterr()
    assert "セキュリティ修正" in captured.err
    assert "3.14.11" in captured.err
