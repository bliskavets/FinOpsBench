import argparse
from pathlib import Path

# Import the *augmented* tool-layer APIs
from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_value,
    compute_absolute_difference,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py
# ---------------------------------------------------------------------------
# Reference, non-agentic solution that demonstrates an end-to-end path – using
# ONLY the public helper functions exposed in tools_augmented.py – to compute
# the answer to the question:
#     "What was the change in billions in remarketing programs between
#      December 31, 2013 and December 31, 2012?"
# ---------------------------------------------------------------------------

def solve() -> str:
    # 1) Discover the internal metric_code that corresponds to the English
    #    concept "remarketing" by keyword search across metric descriptions.
    matching_codes = search_metrics_by_keyword("remarketing")
    if not matching_codes:
        raise RuntimeError("Could not locate any metric related to remarketing.")

    # There should be exactly one – but if additional future metrics appear we
    # conservatively grab the first match.
    metric_code = matching_codes[0]

    # 2) Fetch the numeric values (already stored in billions) for 2012 & 2013.
    value_2013 = get_metric_value(metric_code, 2013)
    value_2012 = get_metric_value(metric_code, 2012)

    # 3) Compute the absolute difference via the provided arithmetic helper.
    delta = compute_absolute_difference(value_2013, value_2012)

    # 4) Convert to a neatly formatted string (e.g. 0.9 rather than 0.90).
    if float(delta).is_integer():
        answer = str(int(delta))
    else:
        answer = ("%f" % delta).rstrip("0").rstrip(".")

    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    result = solve()
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()
