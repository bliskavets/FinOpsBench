import argparse

# Import the richer toolbox built for the augmented DB
from tools_augmented import (
    list_metrics_for_year,
    get_basic_average_shares,
    get_diluted_average_shares,
)


# ---------------------------------------------------------------------------
# Helper – make sure the two required metrics are actually present for 2008
# ---------------------------------------------------------------------------

def _verify_required_metrics(year: int) -> None:
    """Throw if either 'basic' or 'diluted' metrics are missing for the year."""
    available = set(list_metrics_for_year(year))
    required = {"basic", "diluted"}
    missing = required - available
    if missing:
        raise RuntimeError(f"Missing expected share metrics {missing} for {year}")


# ---------------------------------------------------------------------------
# Core logic – identical mathematical formula as in the minimal environment
# ---------------------------------------------------------------------------

def compute_percent_change(year: int = 2008) -> str:
    """Return the percent change between diluted and basic average shares."""
    _verify_required_metrics(year)

    basic = get_basic_average_shares(year)
    diluted = get_diluted_average_shares(year)

    if basic == 0:
        raise ZeroDivisionError("Basic shares outstanding is zero – cannot compute percent change.")

    pct = (diluted - basic) / basic * 100.0
    # two-decimal formatting to match expected answer style
    return f"{pct:.2f}%"


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute percent change of average shares outstanding including dilution for 2008 (augmented DB)",
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_percent_change(2008)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()