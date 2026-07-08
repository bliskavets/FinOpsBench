import argparse
from tools_augmented import (
    get_consolidated_metric_value,
    calculate_delta,
)

# -----------------------------------------------------------------------------
# Constants used by the handcrafted plan
# -----------------------------------------------------------------------------

# Canonical database key for the metric we care about
METRIC_NAME = "cash_cash_equivalents_and_short_term_investments"
EARLIER_YEAR = 2007
LATER_YEAR = 2008


def main():
    """Deterministic (non-agent) script that follows the intended tool-based
    reasoning chain for the augmented environment and writes the final answer
    to the provided --output path.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Retrieve the consolidated metric values for the two comparison years
    # ---------------------------------------------------------------------
    value_2007 = get_consolidated_metric_value(EARLIER_YEAR, METRIC_NAME)
    value_2008 = get_consolidated_metric_value(LATER_YEAR, METRIC_NAME)

    # ---------------------------------------------------------------------
    # 2. Compute the arithmetic delta (increase from 2007 to 2008)
    # ---------------------------------------------------------------------
    increase = calculate_delta(value_2008, value_2007)

    # ---------------------------------------------------------------------
    # 3. Persist plain-text answer so the grader can compare verbatim
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()
