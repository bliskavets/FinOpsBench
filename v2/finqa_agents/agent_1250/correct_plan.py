import argparse
from typing import Tuple

from tools import (
    get_amount_of_revenue_item,
    get_percentage_of_revenue_item,
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _convert_to_billions(amount: float, unit: str) -> float:
    """Normalize *amount* to billions.

    Parameters
    ----------
    amount : float
        The numeric amount.
    unit : str
        Either ``"million"`` or ``"billion"`` (case–insensitive).
    Returns
    -------
    float
        Amount expressed in billions.
    """
    unit_norm = unit.lower()
    if unit_norm == "million":
        return amount / 1_000.0
    if unit_norm == "billion":
        return amount
    raise ValueError(f"Unsupported unit: {unit!r}")


def calculate_total_premiums_and_aso() -> float:
    """Derive the *total premiums & ASO fees* value in billions.

    Strategy
    --------
    We leverage the disclosure that *Tricare Administrative Services Fees* are
    equal to USD 50.1 million and represent **0.4 %** of the *total premiums &
    ASO fees* bucket. By scaling the 0.4 % figure up to 100 %, we can infer the
    aggregate amount:

        total = 50.1 million / 0.4 % ≈ 12.525 billion
    """
    # 1) Retrieve amount & unit for the reference revenue item.
    amount, unit = get_amount_of_revenue_item("Tricare Administrative Services Fees")

    # 2) Retrieve what percentage of the total that item represents.
    pct_of_total = get_percentage_of_revenue_item("Tricare Administrative Services Fees")  # e.g. 0.4

    # 3) Normalise the amount to billions so that our final answer is in billions.
    amount_in_billions = _convert_to_billions(amount, unit)

    # 4) Scale up from the partial percentage to 100 %.
    total_billions = amount_in_billions / (pct_of_total / 100.0)
    return total_billions


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    total_billion = calculate_total_premiums_and_aso()

    # Format with up to three decimals, dropping trailing zeros & dot.
    formatted = (f"{total_billion:.3f}".rstrip("0").rstrip("."))

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(formatted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()
    main(args.output)
