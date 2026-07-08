import argparse

from tools_augmented import (
    get_revenue,
    search_variance_factor,
    get_factor_amount,
)


def _find_retail_price_factor_id() -> str:
    """Locate the factor-id that corresponds to the retail-electric-price impact.

    The augmented tool-set does *not* expose a dedicated helper for this value;
    instead the id has to be discovered by querying the textual descriptions and
    then scanning the result.  This utility encapsulates that logic so the main
    computation function remains tidy.
    """

    # Step 1: free-text search in descriptions.  Using the keyword "retail" is
    # broad enough yet returns only a handful of candidates in the synthetic DB.
    candidates = search_variance_factor("retail")
    for row in candidates:
        # In the augmented DB the canonical id we need is "retail_electric_price".
        if row["id"] == "retail_electric_price":
            return row["id"]

    raise RuntimeError("Could not locate the retail-electric-price variance id")


def compute_answer() -> str:
    """Compute the portion of the net change in revenue due to retail pricing."""

    # 1. Retrieve the two headline revenue figures.
    rev_2009 = get_revenue(2009)
    rev_2010 = get_revenue(2010)

    # 2. Discover and retrieve the specific variance amount for retail pricing.
    retail_factor_id = _find_retail_price_factor_id()
    retail_variance = get_factor_amount(retail_factor_id)

    # 3. Compute the percentage contribution.
    net_change = rev_2010 - rev_2009
    if net_change == 0:
        raise ZeroDivisionError("Net change in revenue is zero; cannot compute percentage.")

    pct = retail_variance / net_change * 100.0
    return f"{pct:.1f}%"


def main():
    return compute_answer()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the correct plan against augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = main()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)
