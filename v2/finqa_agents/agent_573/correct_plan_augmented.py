import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# Attempt to import the richer tool-set first.  If that fails (e.g. because the
# augmented DB has not been generated and, therefore, the schema with `segments`
# does not exist) we transparently fall back to the simple tools from the
# *original* environment.  This makes the plan robust against whichever DB
# generation script the runner executed.
# ---------------------------------------------------------------------------

try:
    from tools_augmented import (
        list_segments,
        get_net_interest_income_managed,
    )

    AUGMENTED_AVAILABLE = True
except Exception:  # pragma: no cover – any import error means fallback
    AUGMENTED_AVAILABLE = False

if not AUGMENTED_AVAILABLE:
    # Fallback helpers from the minimal tool-set
    from tools import (
        fetch_total_net_interest_income_managed,
        fetch_cib_markets_net_interest_income,
    )


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float) -> float:
    """Return `numerator / denominator` expressed as a percentage (0-100)."""
    if denominator == 0:
        raise ValueError("Denominator is zero; cannot compute percentage.")
    return (numerator / denominator) * 100.0


# ---------------------------------------------------------------------------
# Main execution logic
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of CIB-Markets managed-basis NII in total JPMorgan firm-wide managed NII for 2016 (robust to DB variant)."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Path A: Augmented tool-set is present and functional
    # ------------------------------------------------------------------
    if AUGMENTED_AVAILABLE:
        try:
            # Ensure required segments exist; if not, we'll hit the except
            segments = list_segments()
            if "Firmwide" in segments and "CIB Markets" in segments:
                total_managed_nii_2016 = get_net_interest_income_managed(2016, "Firmwide")
                cib_managed_nii_2016 = get_net_interest_income_managed(2016, "CIB Markets")
            else:
                raise RuntimeError("Expected segments not in augmented DB – fallback below.")
        except Exception:
            # Something went wrong with the augmented path – use simple fallback
            total_managed_nii_2016 = None  # signal to switch path
    else:
        total_managed_nii_2016 = None  # augmented not available at all

    # ------------------------------------------------------------------
    # Path B: fallback to the minimal helper functions
    # ------------------------------------------------------------------
    if total_managed_nii_2016 is None:
        total_managed_nii_2016 = fetch_total_net_interest_income_managed(2016)
        cib_managed_nii_2016 = fetch_cib_markets_net_interest_income(2016)

    # ------------------------------------------------------------------
    # Final calculation & output
    # ------------------------------------------------------------------
    pct = calculate_percentage(cib_managed_nii_2016, total_managed_nii_2016)
    answer = f"{pct:.1f}%"  # one decimal place, percent sign

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
