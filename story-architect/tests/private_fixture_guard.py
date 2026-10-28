"""Availability policy for private CanonGuard report fixtures."""

import os
import unittest
from pathlib import Path


REPORTS = (
    Path.home()
    / "StoryArchitect-Staging"
    / "Combat-Cinderella"
    / "reports"
)


def require_reports(*names):
    missing = [
        name for name in names
        if not (REPORTS / name).is_file()
    ]

    if not missing:
        return REPORTS

    message = (
        "Private report fixtures unavailable: "
        + ", ".join(missing)
    )

    if os.environ.get(
        "CANONGUARD_REQUIRE_PRIVATE_FIXTURES"
    ) == "1":
        raise AssertionError(message)

    raise unittest.SkipTest(message)
