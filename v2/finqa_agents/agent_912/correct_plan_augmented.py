import argparse
import re
from pathlib import Path

# Public tools from the *augmented* environment
from tools_augmented import (
    list_period_labels,
    list_components,
    get_component_balance,
    compute_percentage_change,
)

###############################################################################
# Helper utilities (internal – not visible to the LLM agent during evaluation)
###############################################################################

def _select_label(pattern: str, labels):
    """Return the unique element from *labels* that matches *pattern*
    case-insensitively.  Raises ValueError if zero or multiple matches exist."""
    prog = re.compile(pattern, re.IGNORECASE)
    matched = [lbl for lbl in labels if prog.search(lbl)]
    if len(matched) != 1:
        raise ValueError(
            f"Expected exactly one label to match pattern {pattern!r}, found {matched}."
        )
    return matched[0]


def _select_component(name_fragment: str, components):
    """Return the component whose *name_fragment* (case-insensitive) is found
    in exactly one of the *components*."""
    prog = re.compile(name_fragment, re.IGNORECASE)
    matched = [c for c in components if prog.search(c)]
    if len(matched) != 1:
        raise ValueError(
            f"Expected unique component match for fragment {name_fragment!r}; got {matched}."
        )
    return matched[0]

###############################################################################
# main() – deterministic execution of the multi-hop solution strategy
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2012 YoY % change in gross unrecognised tax benefits using augmented tools.")
    parser.add_argument("--output", required=True, help="File to store the final answer.")
    args = parser.parse_args()

    # Step 1 – discover all available period *labels*
    period_labels = list_period_labels()  # tool call #1

    # Step 2 – pick the two labels we need (FY-2011 year-end & FY-2012 year-end)
    label_2011 = _select_label(r"september\s+30\s+2011", period_labels)
    label_2012 = _select_label(r"september\s+28\s+2012", period_labels)

    # Step 3 – find the canonical component name for the *gross* balance
    components = list_components()  # tool call #2
    gross_component = _select_component(r"gross", components)

    # Step 4 – obtain the numeric balances for each (period, component) pair
    amt_2011 = get_component_balance(label_2011, gross_component)  # tool call #3
    amt_2012 = get_component_balance(label_2012, gross_component)  # tool call #4

    # Step 5 – compute the % change (rounded to nearest whole percent per note)
    answer = compute_percentage_change(amt_2011, amt_2012, rounding="nearest")  # tool call #5

    # Persist answer so that the evaluation harness can load it
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
