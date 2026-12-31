import pytest

from build_environment import validate_python


def test_reviewed_python_releases_are_accepted():
    validate_python((3, 12, 16))
    validate_python((3, 14, 11))


def test_old_and_unreviewed_python_releases_are_refused():
    for value in ((3, 12, 10), (3, 14, 2), (3, 13, 7), (3, 15, 0)):
        with pytest.raises(ValueError):
            validate_python(value)
