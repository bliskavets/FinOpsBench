import argparse

from tools import (
    get_after_tax_unrealized_loss,
    get_tax_provision_for_unrealized_loss,
    combine_after_tax_and_tax_provision,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File where the computed answer will be written.",
    )
    args = parser.parse_args()

    # Step-1: pull the after-tax unrealized loss for 2007 (in millions)
    after_tax_loss_2007 = get_after_tax_unrealized_loss(2007)

    # Step-2: fetch the related income-tax provision for the same year (in millions)
    tax_provision_2007 = get_tax_provision_for_unrealized_loss(2007)

    # Step-3: translate the after-tax figure to its pre-tax equivalent
    pre_tax_loss_2007 = combine_after_tax_and_tax_provision(
        after_tax_loss_2007, tax_provision_2007
    )

    # Step-4: emit the answer
    with open(args.output, "w") as f:
        f.write(str(pre_tax_loss_2007))


if __name__ == "__main__":
    main()
