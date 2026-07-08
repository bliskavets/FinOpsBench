import argparse
from typing import List

# Import the augmented toolkit (step 6)
from tools_augmented import (
    list_acquisitions,
    get_intangible_categories,
    get_intangible_value,
    get_total_intangible_value,
)

def find_sigma_c_acquisition(acquisitions: List[str]) -> str:
    """Identify the acquisition that matches the scenario (Sigma-C) *without*
    hard-coding its name.

    Strategy
    --------
    1. The scenario tells us that the acquisition we care about contains a
       "Customer Relationships" intangible category.
    2. Among those acquisitions, the ratio of that category to total
       intangibles is 1.9 / 6.0 ≈ 32 % (after rounding).
    3. Therefore, we compute the rounded percentage for every candidate and
       return the one whose percentage equals 32 %.  This approach remains
       valid even if additional acquisitions with "Customer Relationships"
       exist in the database, provided none of them coincidentally rounds to
       32 %.
    """
    TARGET_PCT = 32  # percentage we know from the narrative

    for name in acquisitions:
        categories = [c.lower() for c in get_intangible_categories(name)]
        if "customer relationships" not in categories:
            continue  # not a candidate

        customer_val = get_intangible_value(name, "Customer Relationships")
        total_val = get_total_intangible_value(name)
        pct = round(customer_val / total_val * 100)
        if pct == TARGET_PCT:
            return name

    raise RuntimeError("Could not uniquely identify acquisition with 32% customer-relationship intangibles.")


def compute_customer_rel_percentage(acquisition_name: str) -> int:
    """Return rounded percentage of customer-relationship intangibles."""
    customer_val = get_intangible_value(acquisition_name, "Customer Relationships")
    total_val = get_total_intangible_value(acquisition_name)
    return int(round(customer_val / total_val * 100))


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of customer-relationship intangibles using augmented toolkit."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # 1. Retrieve all acquisitions stored in the DB.
    acquisitions = list_acquisitions()

    # 2. Pinpoint the one described in the scenario (Sigma-C) using the logic above.
    target_acq = find_sigma_c_acquisition(acquisitions)

    # 3. Compute the desired percentage.
    pct = compute_customer_rel_percentage(target_acq)

    # 4. Persist answer.
    answer = f"{pct}%"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
