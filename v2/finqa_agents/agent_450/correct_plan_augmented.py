import argparse
from tools_augmented import (
    list_available_derivative_metrics,
    get_specific_derivative_metric,
    compare_two_numbers,
)

"""
correct_plan_augmented.py
-------------------------
Determines whether the fair value (FV) of derivative receivables increased
from 2017 to 2018 using the *augmented* tool set.

The chain deliberately performs several hops:
1. Discover all derivative metrics that exist for 2018.              (list_available_derivative_metrics)
2. From that list, select the canonical metric name
   "fair_value_receivables" (this establishes the correct key).
3. Fetch the 2018 value for that metric.                             (get_specific_derivative_metric)
4. Fetch the 2017 value for the same metric.                         (get_specific_derivative_metric)
5. Compare the two figures to decide if the 2018 value is higher.     (compare_two_numbers)
6. Translate the comparison result to the required yes/no answer and
   write it to the requested --output file.

Note: We *could* jump straight to get_fair_value_derivative_receivables, but
intentionally follow a longer path to mirror what an agent might need to do
when unsure of the exact metric name.
"""

ANSWER_MAP = {
    "greater": "yes",   # 2018 > 2017 → increased
    "less": "no",       # 2018 < 2017 → decreased
    "equal": "no",      # unchanged counts as "did not increase"
}

def main():
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # Step 1: Discover available derivative metrics for 2018
    metrics_2018 = list_available_derivative_metrics(2018)

    # Step 2: Identify the metric name that corresponds to fair value of derivative receivables
    # We expect it to be present in the list; fail loudly otherwise.
    TARGET_METRIC = "fair_value_receivables"
    if TARGET_METRIC not in metrics_2018:
        raise RuntimeError(
            f"Expected metric '{TARGET_METRIC}' not found for 2018. Available: {metrics_2018}"
        )

    # Step 3 & 4: Retrieve metric values for both years
    fv_2018 = get_specific_derivative_metric(2018, TARGET_METRIC)
    fv_2017 = get_specific_derivative_metric(2017, TARGET_METRIC)

    # Step 5: Compare the numbers
    comparison = compare_two_numbers(fv_2018, fv_2017)

    # Step 6: Map to yes/no and persist
    answer = ANSWER_MAP[comparison]

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()