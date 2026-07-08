import argparse
from pathlib import Path

# Augmented toolset -----------------------------------------------------------
from tools_augmented import (
    list_quarters_with_sbc,  # used for true computation (multi-hop)
    get_headcount,           # decoy – fetched but not used
)

# -----------------------------------------------------------------------------
# Helper: generic percentage-change calculator
# -----------------------------------------------------------------------------

def pct_change(old: float, new: float) -> int:
    """Return percentage change from *old* to *new*, rounded to nearest int."""
    if old == 0:
        raise ZeroDivisionError("Cannot calculate change from a base of zero.")
    return round((new - old) / old * 100)


# -----------------------------------------------------------------------------
# Main – follow the reference plan but through the *augmented* API layer.
# Steps
#   1) Retrieve all four quarterly net-of-tax figures for 2011.
#   2) Sum them for the annual 2011 total.
#   3) Do the same for 2012.
#   4) Compute percentage change and format.
#   5) (Red-herring) Fetch an unrelated metric to imitate distraction.
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute correct answer using augmented tool stack and write to file."
    )
    parser.add_argument("--output", required=True, help="Path where answer will be stored.")
    args = parser.parse_args()

    # --- Year 2011 -----------------------------------------------------------
    quarters_2011 = list_quarters_with_sbc(2011, tax_status="net")
    total_2011 = sum(amount for _q, amount in quarters_2011)

    # --- Year 2012 -----------------------------------------------------------
    quarters_2012 = list_quarters_with_sbc(2012, tax_status="net")
    total_2012 = sum(amount for _q, amount in quarters_2012)

    # --- Analytics -----------------------------------------------------------
    change_pct = pct_change(total_2011, total_2012)
    answer = f"{change_pct}%"  # keep the sign as produced by round()

    # --- Decoy call (value ignored) -----------------------------------------
    try:
        _ = get_headcount(2012, "R&D")
    except Exception:
        # If decoy table missing, computation is unaffected.
        pass

    # --- Persist answer ------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()