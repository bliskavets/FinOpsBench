import argparse
from decimal import Decimal, ROUND_HALF_UP

# Import the high-level data-access tools we exposed to the agent.
import tools


def compute_net_change_for_2008() -> str:
    """Follow the reasoning steps required to answer the question.

    1. Retrieve Entergy Louisiana's net revenue for 2007 and 2008 using the
       provided abstraction layer (tools.get_net_revenue).
    2. Compute the difference: 2008 – 2007.  A negative value therefore means
       2008 revenue is lower than 2007 revenue.
    3. Return the result as a string, keeping a single digit after the decimal
       (e.g., "-31.9").
    """

    # Step 1 – obtain the two figures (values are in *millions* of USD)
    rev_2007 = tools.get_net_revenue(2007)
    rev_2008 = tools.get_net_revenue(2008)

    # Step 2 – compute the change
    net_change = rev_2008 - rev_2007  # will be negative in this case

    # Step 3 – format consistently with one decimal place (per the table)
    # Using Decimal to avoid floating-point artefacts like "-31.900000000023".
    net_change_str = (
        Decimal(str(net_change))
        .quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        .normalize()
        .to_eng_string()
    )

    return net_change_str


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue for 2008 vs 2007.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_net_change_for_2008()

    # Persist the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
