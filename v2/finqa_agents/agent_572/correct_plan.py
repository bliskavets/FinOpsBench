import argparse
from tools import (
    get_metric_value,
    get_yearly_delta,
    convert_value,
)

def compute_2007_investment_advisory_revenue() -> int:
    """Derive the 2007 investment-advisory revenues (in millions of dollars).

    Steps (all via tool calls):
      1. Retrieve the 2008 revenue figure – it is stored in *billions*.
      2. Convert that 2008 figure to *millions*.
      3. Retrieve the year-over-year absolute delta (2008 minus 2007) that is
         stored in *millions*.
      4. Back out the 2007 number:  value_2007 = value_2008 - delta.
    """

    # ------------------------------------------------------------------
    # Step 1: Pull the 2008 metric value & its unit via the public tool.
    # ------------------------------------------------------------------
    value_2008, unit_2008 = get_metric_value(2008, "investment_advisory_revenue")

    # ------------------------------------------------------------------
    # Step 2: Convert to millions so that both numbers are in the same unit.
    # ------------------------------------------------------------------
    value_2008_mn = convert_value(value_2008, from_unit=unit_2008, to_unit="million")

    # ------------------------------------------------------------------
    # Step 3: Fetch the delta between 2007 and 2008 (already in millions).
    # ------------------------------------------------------------------
    delta_07_08, delta_unit = get_yearly_delta(2007, 2008, "investment_advisory_revenue")

    if delta_unit.lower() != "million":
        # Normalise just in case future schemas differ.
        delta_07_08 = convert_value(delta_07_08, from_unit=delta_unit, to_unit="million")

    # ------------------------------------------------------------------
    # Step 4: Algebra – delta = value_2008 - value_2007  =>  value_2007 = value_2008 - delta
    # ------------------------------------------------------------------
    value_2007_mn = value_2008_mn - delta_07_08

    # Question expects an integer (millions of dollars).
    return int(round(value_2007_mn))


def main():
    parser = argparse.ArgumentParser(description="Compute 2007 investment advisory revenues using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()

    answer = compute_2007_investment_advisory_revenue()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
