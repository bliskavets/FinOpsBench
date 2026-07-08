import argparse
from tools import search_business_unit, get_metric_value, compute_ratio


def find_target_business_unit() -> str:
    """Identify the business unit that represents North American operations.

    We do a keyword search for the phrase "north american" and then pick the
    business-unit name that contains the keyword.  In the synthetic DB generator
    we used the canonical spelling "Insurance North American", so this helper
    finds it dynamically instead of hard-coding the string.
    """
    candidates = search_business_unit("north american")
    if not candidates:
        raise ValueError("No business unit containing 'north american' found in the database.")
    # If multiple are returned keep the one that includes the word "Insurance" to
    # be closer to the scenario wording.  Fall back to the first entry otherwise.
    for c in candidates:
        if "insurance" in c.lower():
            return c
    return candidates[0]


def main(output_path: str):
    # 1. Identify the correct business unit.
    bu_name = find_target_business_unit()

    # 2. Fetch required metrics for 2008.
    prior_period = get_metric_value(bu_name, 2008, "prior_period_development")
    catastrophe = get_metric_value(bu_name, 2008, "catastrophe_losses")

    # 3. Compute the ratio rounded to 2 decimal places.
    ratio = compute_ratio(prior_period, catastrophe, decimals=2)

    # 4. Persist the result.
    with open(output_path, "w") as f:
        f.write(f"{ratio}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ratio of 2008 prior period development to catastrophe losses for North American operations.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)