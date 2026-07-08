import argparse
from tools import (
    get_metric_ids_containing,
    get_tax_rate,
    calculate_difference,
)

TARGET_YEAR = 2017


def _find_single_metric_id(keyword: str) -> int:
    """Helper that fetches exactly one metric id containing the *keyword*.
    Raises a ValueError if zero or multiple matches are found so that the
    pipeline fails loudly if the synthetic DB contents are not as expected.
    """
    ids = get_metric_ids_containing(keyword)
    if len(ids) == 0:
        raise ValueError(f"No metric containing keyword '{keyword}' found.")
    if len(ids) > 1:
        raise ValueError(
            f"Keyword '{keyword}' is ambiguous – multiple metric ids returned: {ids}."
        )
    return ids[0]


def compute_answer() -> str:
    """Implements the correct multi-step plan using only the exposed tools."""
    # 1️⃣ Locate the metric IDs we need ---------------------------------------
    gaap_id = _find_single_metric_id("u.s. gaap")
    adj_id = _find_single_metric_id("adjusted effective income tax rate 2014")

    # 2️⃣ Retrieve the 2017 rates --------------------------------------------
    gaap_rate_2017 = get_tax_rate(gaap_id, TARGET_YEAR)
    adj_rate_2017 = get_tax_rate(adj_id, TARGET_YEAR)

    # 3️⃣ Compute the formatted difference -----------------------------------
    answer = calculate_difference(gaap_rate_2017, adj_rate_2017, decimal_places=1)
    return answer


def main():
    parser = argparse.ArgumentParser(
        description="Compute the difference between U.S. GAAP and adjusted non-GAAP effective tax rates for 2017 and write it to the output file.")
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the answer will be written.",
    )
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
