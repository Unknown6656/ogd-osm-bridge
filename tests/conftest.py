"""Pytest configuration and fixtures."""

import pathlib

FIXTURES_DIR = pathlib.Path(__file__).parent / "fixtures"


def read_fixture(name: str) -> str:
    """Read a fixture file by name."""
    return (FIXTURES_DIR / name).read_text()
