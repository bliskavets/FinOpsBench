import argparse
from tools import get_fair_value_derivative_receivables, compare_two_numbers

"""
correct_plan.py
----------------
This script answers the question:
    "Did the fair value of derivative receivables increase from 2017 to 2018?"

It follows a multi-step reasoning chain using the helper tools:
1. Fetch the 2018 fair value via get_fair_value_derivative_receivables.
2. Fetch the 2017 fair value via the same tool.
3. Compare the two numbers with compare_two_numbers.
4. Translate the comparison result to the required yes/no answer.

The answer is written to the file supplied with --output.
"""

ANSWER_MAP = {
    "greater": "yes",   # 2018 > 2017 → value increased
    "less": "no",       # 2018 < 2017 → value decreased
    "equal": "no",      # treat unchanged as “no” (did not increase)
}

def main():
    parser = argparse.ArgumentParser(description="Execute the correct plan to answer the FV change question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: retrieve fair values for the two years of interest
    fv_2018 = get_fair_value_derivative_receivables(2018)
    fv_2017 = get_fair_value_derivative_receivables(2017)

    # Step 2: compare the figures
    comparison_result = compare_two_numbers(fv_2018, fv_2017)

    # Step 3: map comparison to yes/no as specified by the question wording
    answer = ANSWER_MAP[comparison_result]

    # Step 4: persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
