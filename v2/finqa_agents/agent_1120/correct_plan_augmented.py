import argparse
from tools_augmented import (
    get_type_id_by_name,
    get_assumption_value_for_year,
    compute_percent_change,
)


def main() -> str:
    """Compute the percent change in the Black–Scholes risk-free rate from
    2003 to 2004 using the augmented tool set.

    The calculation purposefully follows a *multi-hop* path:
        1. Resolve the catalogue id for the "risk_free_rate" assumption.
        2. Retrieve the numeric value for 2003.
        3. Retrieve the numeric value for 2004.
        4. Apply the generic percentage-change post-processor.
    """

    # 1. Identify the internal key for the risk-free rate category.
    type_id = get_type_id_by_name("risk_free_rate")
    if type_id is None:
        raise RuntimeError("Could not resolve type id for 'risk_free_rate'.")

    # 2–3. Pull the concrete numeric values (stored as percentage points).
    base_year = 2003
    new_year = 2004
    base_rate = get_assumption_value_for_year(type_id, base_year)
    new_rate = get_assumption_value_for_year(type_id, new_year)

    if base_rate is None or new_rate is None:
        raise RuntimeError("Missing risk-free rate for required years.")

    # 4. Compute Δ% and format.
    pct_change = compute_percent_change(base_rate, new_rate)
    answer = f"{round(pct_change, 1)}%"  # one decimal place as per disclosure
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
