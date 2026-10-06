"""Smoke test: the tracehound package is installed and importable."""

import tracehound


def test_package_is_importable() -> None:
    assert tracehound.__name__ == "tracehound"
