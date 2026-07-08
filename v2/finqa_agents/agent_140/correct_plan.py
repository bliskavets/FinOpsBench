import argparse
from pathlib import Path

# Import the high-level tools that sit on top of the SQLite database
from tools import (
    get_expected_benefit_payment,
    calculate_percent_change,
    set_db_path,
)


def main(output_path: Path, db_path: Path | None = None):
    """Run the deterministic plan to obtain the answer and save it.

    Parameters
    ----------
    output_path : Path
        Where the final answer string should be written.
    db_path : Path | None, default None
        Optional path to the SQLite database.  If *None*, the default path
        from ``tools`` is used.
    """

    # If an explicit database location is supplied, propagate it to the tools
    if db_path is not None:
        set_db_path(db_path)

    # ------------------------------------------------------------------
    # Step 1: Retrieve the two numbers needed from the database via tools
    # ------------------------------------------------------------------
    payment_2017 = get_expected_benefit_payment(2017)
    payment_2018 = get_expected_benefit_payment(2018)

    # Guard rails in case the synthetic DB is corrupted or incomplete
    if payment_2017 is None:
        raise ValueError("Expected benefit payment for 2017 not found in DB.")
    if payment_2018 is None:
        raise ValueError("Expected benefit payment for 2018 not found in DB.")

    # ------------------------------------------------------------------
    # Step 2: Compute the percent change using the dedicated tool
    # ------------------------------------------------------------------
    percent_change = calculate_percent_change(payment_2017, payment_2018)

    # Business convention in the given disclosure: round to the nearest whole %
    percent_change_rounded = round(percent_change)

    # ------------------------------------------------------------------
    # Step 3: Persist the human-readable answer (e.g. "11%")
    # ------------------------------------------------------------------
    answer_str = f"{percent_change_rounded}%"
    output_path.write_text(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True, help="File to write the answer string to.")
    parser.add_argument(
        "--db_path",
        type=Path,
        default=None,
        help="Optional path to the SQLite database. If omitted, the default path defined in tools.py is used.",
    )
    args = parser.parse_args()

    main(args.output, args.db_path)
