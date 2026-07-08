import argparse
import os
from typing import Optional

# Import the public tool-layer.  The implementation inside *tools.py* now
# supports an environment variable (``SYNTHETIC_DB_PATH``) that points to the
# SQLite file.  We simply set the variable when a --db_path CLI flag is
# supplied so that **all** downstream tool calls automatically pick up the
# correct location.
from tools import (
    list_all_investments,
    get_investment_proceeds,
    get_investment_gain,
    calculate_percentage,
)

###############################################################################
# Internal helper – embodies the multi-hop reasoning chain                  #
###############################################################################

def _solve(fiscal_year: int = 2013) -> str:
    """Return the percentage gain for the Clearwire transactions (Q3-2013)."""

    # 1️⃣  Identify the investment that relates to Clearwire.
    clearwire_name: Optional[str] = None
    for inv in list_all_investments():
        if "clearwire" in inv.lower():
            clearwire_name = inv
            break
    if clearwire_name is None:
        raise ValueError("Clearwire investment not found in database.")

    # 2️⃣  Fetch *proceeds* and *gain* (in millions) via separate tools.
    proceeds = get_investment_proceeds(clearwire_name, fiscal_year)
    gain = get_investment_gain(clearwire_name, fiscal_year)

    if proceeds is None or gain is None:
        raise ValueError("Proceeds or gain missing for Clearwire in FY %d" % fiscal_year)

    # 3️⃣  Convert to percentage string rounded to 1 decimal place (e.g. "93.4%").
    percent_str = calculate_percentage(gain, proceeds, decimals=1)
    if percent_str is None:
        raise ZeroDivisionError("Proceeds were zero; cannot compute percentage.")

    return percent_str

###############################################################################
# CLI entry-point                                                           #
###############################################################################

def main():  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Compute the Clearwire gain percentage.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    parser.add_argument(
        "--db_path",
        default=None,
        help="Path to the SQLite database produced by synthetic_db_generator.py."
    )
    args = parser.parse_args()

    # If the caller supplies --db_path, propagate it to the tool-layer via an
    # environment variable that *tools.py* knows to inspect.
    if args.db_path:
        os.environ["SYNTHETIC_DB_PATH"] = args.db_path

    answer = _solve()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
