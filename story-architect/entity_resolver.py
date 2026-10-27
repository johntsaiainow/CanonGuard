import re

PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"CC[-_](CHR|EQP|EQ|ARM|WPN|SHIP)[-_]?(\d+)"
    r"([A-Za-z]?(?=[-_.]|$))",
    re.IGNORECASE,
)

def extract_id(filename):
    match = PATTERN.search(filename)

    if match:
        category, number, suffix = match.groups()
        return f"CC-{category.upper()}-{number}{suffix.upper()}"

    # Legacy Wiki filenames without a separator.
    legacy = re.match(
        r"(?i)^cc[-_]chr[-_]?(001combat|002shadow)(?:[-_.]|$)",
        filename,
    )

    if legacy:
        return {
            "001combat": "CC-CHR-001",
            "002shadow": "CC-CHR-002",
        }[legacy.group(1).lower()]

    return None

