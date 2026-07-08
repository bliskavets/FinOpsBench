import argparse
from tools import get_pre_tax_catastrophe_loss, compute_ratio


def main():
    parser = argparse.ArgumentParser(description="Derive the requested ratio of pre-tax catastrophe losses.")
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    args = parser.parse_args()

    # Step 1 – pull the two required loss figures (two independent tool calls)
    loss_2010 = get_pre_tax_catastrophe_loss(2010)
    loss_2009 = get_pre_tax_catastrophe_loss(2009)

    # Step 2 – compute the ratio via the dedicated math helper (third hop)
    ratio = compute_ratio(loss_2010, loss_2009)  # already rounded to two decimals

    # Step 3 – persist the answer exactly as a string with two decimal places
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(f"{ratio:.2f}")


if __name__ == "__main__":
    main()
