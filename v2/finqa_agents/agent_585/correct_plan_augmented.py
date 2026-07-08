import argparse

# Import the higher-level helpers that wrap the SQLite database
from tools_augmented import (
    list_share_classes,
    get_annual_dividend_for_year,
    calculate_quarterly_dividend,
)

COMPANY_NAME = "Celanese"
REFERENCE_YEAR = 2005  # The scenario is explicit that the policy began in 2005


# ---------------------------------------------------------------------------
# Helper functions implementing the reasoning chain
# ---------------------------------------------------------------------------

def select_series_a_common(share_classes):
    """Given a list of share-class names, return the one that corresponds to
    Celanese Series A Common Stock.  We simply look for the simultaneous
    presence of the substrings "series", "a" and "common" (case-insensitive)."""
    for cls in share_classes:
        name = cls.lower()
        if "series" in name and "a" in name and "common" in name:
            return cls
    raise ValueError("Series A Common Stock not found for company ‘Celanese’.")


def compute_quarterly_dividend(company: str, year: int) -> float:
    """Full multi-hop pipeline:
        1. Enumerate share classes for the company.
        2. Isolate the Series A common stock class.
        3. Look up the annual dividend policy that covers the supplied year.
        4. Convert the annual figure into a per-quarter value.
    Returns the per-quarter dividend in millions (float)."""

    # 1 & 2 — Discover and pick the correct share class
    share_classes = list_share_classes(company, only_active=True)
    target_class = select_series_a_common(share_classes)

    # 3 — Retrieve the annual dividend that applies to the reference year
    annual_millions = get_annual_dividend_for_year(company, target_class, year)

    # 4 — Convert to a quarterly number
    return calculate_quarterly_dividend(annual_millions)


# ---------------------------------------------------------------------------
# Entry-point wrapper expected by the grading harness
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan: compute anticipated quarterly cash dividend (in millions)."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    quarterly_millions = compute_quarterly_dividend(COMPANY_NAME, REFERENCE_YEAR)

    # Format exactly as required (strip trailing zeros for whole numbers like 6.25 → "6.25")
    answer = ("{:.10f}".format(quarterly_millions)).rstrip("0").rstrip(".")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
