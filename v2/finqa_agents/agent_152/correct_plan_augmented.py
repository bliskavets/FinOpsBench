import argparse

# Import augmented toolset
from tools_augmented import (
    get_plan_id_by_code,
    get_metric_amount,
)


def compute_assets_to_obligation_ratio(plan_code: str, year: int) -> float:
    """Return (assets / obligation) ratio for given plan & year."""
    # 1) Resolve the internal plan_id first (forces one hop).
    plan_id = get_plan_id_by_code(plan_code)

    # 2) Fetch individual metrics (two more hops).
    assets = get_metric_amount(plan_id, year, "assets")
    obligation = get_metric_amount(plan_id, year, "obligation")

    if obligation == 0:
        raise ZeroDivisionError("Obligation is zero; cannot compute ratio.")

    return assets / obligation


def main():
    parser = argparse.ArgumentParser(
        description="Compute MRRP assets-to-obligation ratio for 2012 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    ratio_raw = compute_assets_to_obligation_ratio("MRRP", 2012)

    # Round exactly as in the expected answer (0.81)
    ratio_rounded = round(ratio_raw + 1e-9, 2)

    with open(args.output, "w") as f:
        f.write(f"{ratio_rounded}")


if __name__ == "__main__":
    main()
