import argparse
from typing import List

# Import the abstracted tools that hide all SQL details.
from tools import get_available_years, get_basis_point_increase


TARGET_YEARS: List[int] = [2010, 2009]


def compute_ratio(numerator: float, denominator: float, precision: int = 3) -> float:
    """Return *numerator/denominator* rounded to *precision* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    return round(numerator / denominator, precision)


def main() -> str:
    """Derive the requested ratio using the high-level database tools.

    Steps:
    1. Consult *get_available_years()* to make sure the database contains the
       two years that are needed for the calculation.
    2. Pull the one-basis-point increase values for 2010 and 2009 via
       *get_basis_point_increase()*.
    3. Compute the ratio 2010/2009 to three decimal places as required.
    4. Return the ratio as a string so that callers (and test harnesses)
       can serialize it easily.
    """

    # 1️⃣  Ensure data availability -------------------------------------------------
    available_years = set(get_available_years())
    missing = [y for y in TARGET_YEARS if y not in available_years]
    if missing:
        raise ValueError(f"Missing required year(s) in the database: {missing}")

    # 2️⃣  Retrieve the numerical values -------------------------------------------
    val_2010 = get_basis_point_increase(2010)
    val_2009 = get_basis_point_increase(2009)

    # 3️⃣  Compute the ratio --------------------------------------------------------
    ratio = compute_ratio(val_2010, val_2009, precision=3)

    return str(ratio)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using the provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
