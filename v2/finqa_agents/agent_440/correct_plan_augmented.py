import argparse

from tools_augmented import (
    get_reporting_period_id,
    get_metric_after_tax_amount,
    get_metric_tax_effect,
    compute_pre_tax_amount,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Resolve the internal reporting-period identifier for 2007
    # ------------------------------------------------------------------
    period_id_2007 = get_reporting_period_id(2007)

    # ------------------------------------------------------------------
    # Step-2: Fetch the AFTER-TAX unrealised loss amount for that period
    # ------------------------------------------------------------------
    after_tax_loss = get_metric_after_tax_amount(period_id_2007, "UNREALIZED_LOSS")

    # ------------------------------------------------------------------
    # Step-3: Obtain the associated income-tax effect (provision / benefit)
    # ------------------------------------------------------------------
    tax_effect = get_metric_tax_effect(period_id_2007, "UNREALIZED_LOSS")

    # ------------------------------------------------------------------
    # Step-4: Translate the after-tax figure to its PRE-TAX equivalent
    # ------------------------------------------------------------------
    pre_tax_loss = compute_pre_tax_amount(after_tax_loss, tax_effect)

    # ------------------------------------------------------------------
    # Step-5: Emit the final answer as a string
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(pre_tax_loss))


if __name__ == "__main__":
    main()