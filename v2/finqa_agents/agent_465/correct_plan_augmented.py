import argparse

# Import the public tool‐API that the augmented environment exposes
from tools_augmented import (
    filter_plan_names_by_keywords,
    get_payment_amount,
    get_period_labels_between,
    get_total_payment_for_plan,
)


TARGET_KEYWORDS = [
    "qualified",
    "defined",
    "benefit",
    "pension",
]  # the words that uniquely identify the required plan


def _select_target_plan() -> str:
    """Return the single plan name that matches the scenario description."""
    matches = filter_plan_names_by_keywords(TARGET_KEYWORDS)
    if not matches:
        raise RuntimeError("No plan matched all target keywords – DB may be corrupted.")
    if len(matches) > 1:
        # In theory duplicates are possible, be explicit.
        raise RuntimeError(f"Ambiguous plan match: {matches}")
    return matches[0]


def compute_ratio() -> float:
    """Follow a multi-hop path through the public tools to answer the question."""
    # Hop-1: discover the exact plan name via keyword filtering
    plan_name = _select_target_plan()

    # Hop-2: obtain the 2018 payment amount (in millions)
    amt_2018 = get_payment_amount(plan_name, "2018")
    if amt_2018 is None:
        raise ValueError("Missing 2018 payment for the target plan.")

    # Hop-3: discover which period labels cover the years 2023–2027 inclusive
    labels_post_2023 = get_period_labels_between(2023, 2027)
    if not labels_post_2023:
        raise ValueError("Could not find any period labels for 2023-2027 range.")

    # Hop-4: aggregate the amounts for those period labels
    amt_post_2023 = get_total_payment_for_plan(plan_name, labels_post_2023)
    if amt_post_2023 == 0:
        raise ValueError("Aggregated payment for years after 2023 is zero – data issue.")

    ratio = amt_post_2023 / amt_2018
    return round(ratio, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of future benefit payments (post-2023) to the 2018 value "
                    "using the *augmented* toolset."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio()
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
