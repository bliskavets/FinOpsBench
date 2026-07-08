import argparse
from tools_augmented import (
    get_business_unit_id,
    compute_annual_revenue,
)


def compute_ratio_for_2003() -> float:
    """Compute the Investor Services to Treasury Services revenue ratio for fiscal year 2003
    using the *augmented* tool-layer (multiple hops via BU id ➜ quarterly ➜ annual).
    """
    year = 2003

    # -------------------------------------------------------------
    # Step 1 – Resolve human-readable names to internal surrogate IDs
    # -------------------------------------------------------------
    treasury_id = get_business_unit_id("Treasury Services")
    investor_id = get_business_unit_id("Investor Services")

    # -------------------------------------------------------------
    # Step 2 – Compute the *annual* revenue for each business unit from
    #          their four quarterly facts (tools_augmented abstracts
    #          the summation for us via compute_annual_revenue).
    # -------------------------------------------------------------
    treasury_revenue = compute_annual_revenue(treasury_id, year)
    investor_revenue = compute_annual_revenue(investor_id, year)

    if treasury_revenue == 0:
        raise ZeroDivisionError("Treasury Services revenue is zero for 2003 – cannot compute ratio.")

    ratio = investor_revenue / treasury_revenue
    return round(ratio, 2)


def main(output_path: str):
    answer = compute_ratio_for_2003()
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the Investor Services / Treasury Services revenue ratio for 2003 using augmented tools."    )
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()
    main(args.output)
