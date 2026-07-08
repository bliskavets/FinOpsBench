import argparse
from pathlib import Path

# Import the *augmented* tool layer which exposes fine-grained helpers.
from tools_augmented import get_shares


# -----------------------------------------------------------------------------
# Helper functions – keep the logic explicit so that the reasoning path mirrors
# what a future agent is expected to perform (multiple tool hops).
# -----------------------------------------------------------------------------

def fetch_required_shares(company: str, year: int) -> tuple[int, int]:
    """Return (granted_shares, vested_shares) for *company* in *year*.

    This function purposefully uses the low-level `get_shares` tool twice
    instead of the convenience `compute_ratio` helper so that the canonical
    plan exercises the same multi-hop path the agent will need to discover.
    """

    granted = get_shares(company, year, "granted")
    vested = get_shares(company, year, "vested")
    return granted, vested


def calculate_ratio(granted: int, vested: int) -> float:
    """Compute the ratio of granted to vested shares, with error handling."""
    if vested == 0:
        raise ZeroDivisionError("Vested share count is zero – cannot divide.")
    return granted / vested


def format_ratio(ratio: float) -> str:
    """Round to two decimals and format as string (strip leading 0 if >=1)."""
    rounded = round(ratio + 1e-9, 2)
    return (f"{rounded:.2f}".lstrip("0") if rounded >= 1 else f"{rounded:.2f}")


# -----------------------------------------------------------------------------
# Main entry-point -------------------------------------------------------------
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1) Gather the fundamental data points via the tool layer.
    # --------------------------------------------------------------
    granted_shares, vested_shares = fetch_required_shares("Humana Inc.", 2007)

    # --------------------------------------------------------------
    # 2) Perform business calculation in plain Python – no magic numbers.
    # --------------------------------------------------------------
    raw_ratio = calculate_ratio(granted_shares, vested_shares)

    # --------------------------------------------------------------
    # 3) Final presentation formatting as expected by the evaluator.
    # --------------------------------------------------------------
    answer_str = format_ratio(raw_ratio)

    # Persist result ------------------------------------------------
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
