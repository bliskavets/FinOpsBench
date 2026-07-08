import argparse
import re
from tools import (
    list_case_activity_labels,
    get_case_value,
    compute_difference,
)


def select_label(labels, pattern):
    """Return the first label that matches the given regex pattern (case-insensitive)."""
    regex = re.compile(pattern, re.I)
    for lbl in labels:
        if regex.search(lbl):
            return lbl
    raise ValueError(f"No label matching pattern '{pattern}' was found.")


def main():
    parser = argparse.ArgumentParser(description="Derive net asbestos-case increase for 2010 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # 1. Discover which labels exist in the case-activity disclosure.
    labels = list_case_activity_labels()

    # 2. Identify the beginning and ending balance labels by pattern.
    start_label = select_label(labels, r"as of\s+december\s+31\s+2009")
    end_label = select_label(labels, r"as of\s+december\s+31\s+2010")

    # 3. Retrieve their numeric values.
    start_value = get_case_value(start_label)
    end_value = get_case_value(end_label)

    # 4. Compute the net change (increase / decrease).
    net_change = compute_difference(initial=start_value, final=end_value)

    # 5. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(net_change))


if __name__ == "__main__":
    main()
