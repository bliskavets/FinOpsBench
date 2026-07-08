import argparse

from tools import get_pre_tax_catastrophe_loss, compute_ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # 1. Obtain the individual catastrophe loss figures via the provided tools
    loss_2014 = get_pre_tax_catastrophe_loss(2014)
    loss_2013 = get_pre_tax_catastrophe_loss(2013)

    # 2. Compute their ratio using the helper tool
    ratio = compute_ratio(loss_2014, loss_2013, precision=2)

    # 3. Persist the result
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
