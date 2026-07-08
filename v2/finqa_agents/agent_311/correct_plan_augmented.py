import argparse
from tools_augmented import find_metric_code, get_metric_value, percentage_point_change


def format_answer(value: float) -> str:
    """Format the float so that 1.0 → '1' and 1.3 → '1.3' etc."""
    s = str(value)
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return s


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Identify the metric code programmatically via its name.
    # ------------------------------------------------------------------
    metric_code = find_metric_code("cash-to-debt ratio")  # returns e.g. 'cash_to_debt_ratio'

    # ------------------------------------------------------------------
    # Step-2  Fetch metric values for 2006 and 2005 (Consolidated segment).
    # ------------------------------------------------------------------
    ratio_2006 = get_metric_value(metric_code, 2006)  # → 2.9
    ratio_2005 = get_metric_value(metric_code, 2005)  # → 1.6

    # ------------------------------------------------------------------
    # Step-3  Compute the change in percentage points and format.
    # ------------------------------------------------------------------
    change_pp = percentage_point_change(ratio_2006, ratio_2005)  # → 1.3
    answer_str = format_answer(change_pp)

    with open(args.output, 'w') as f:
        f.write(answer_str)


if __name__ == '__main__':
    main()
