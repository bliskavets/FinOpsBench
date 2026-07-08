import argparse
import re

# ---------------------------------------------------------------------------
# Scenario text (excerpt) – must include the table row so we can *parse* it.
# ---------------------------------------------------------------------------
SCENARIO_TEXT = """
... preceding narrative omitted for brevity ...
|plan category|number of securitiesto be issued uponexercise ofoutstanding options warrants and rights ( 1 ) ( a ) ( b )|weighted-averageexercise price ofoutstanding options warrants and rights|number of securitiesremaining available forfuture issuance underequity compensationplans ( excludingsecurities reflected in column ( a ) ) ( c )|
|-|-|-|-|
|equity compensation plans approved by security holders|1471449|$ 136.62|3578241|
... subsequent narrative omitted ...
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_numbers(text: str):
    """Locate the equity-plan row and return *issued* and *remaining* counts.

    We look for a pipe-delimited row that starts with the exact phrase
    "equity compensation plans approved by security holders" and then capture
    (1) the number of securities to be issued upon exercise of outstanding
    options/warrants/rights and (2) the number of securities remaining that are
    still available for future issuance.
    """

    # Regex explained briefly:
    # 1) literal phrase (case-insensitive)
    # 2) a literal pipe
    # 3) capture group for the first integer (may contain commas)
    # 4) another pipe then a dollar sign and the weighted-avg price (we ignore)
    # 5) another pipe and capture group for the *remaining* integer (commas OK)
    pattern = re.compile(
        r"equity compensation plans approved by security holders\|\s*([0-9,]+)\|\s*\$\s*([0-9]*\.?[0-9]+)\|\s*([0-9,]+)",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the equity-plan row in the scenario text.")

    issued_raw, _ignored_price, remaining_raw = match.groups()
    issued = int(issued_raw.replace(",", ""))
    remaining = int(remaining_raw.replace(",", ""))
    return issued, remaining


def calculate_portion(issued: int, remaining: int) -> str:
    """Return the issued/total percentage as a string with one decimal place."""
    total = issued + remaining
    portion = (issued / total) * 100 if total else 0
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # 1️⃣  Extract numbers from the embedded scenario text
    issued, remaining = extract_numbers(SCENARIO_TEXT)

    # 2️⃣  Compute the portion of securities already issued
    answer = calculate_portion(issued, remaining)

    # 3️⃣  Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
