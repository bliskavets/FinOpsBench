import argparse
from tools import get_useful_life_for_category


def main(output_path: str):
    """Compare the weighted-average useful life (in years) of two specific
    intangible-asset categories and answer the yes/no question stated in the
    scenario.

    Question restated:
        Is the weighted average useful life greater for *purchased technology*
        than for *customer contracts and relationships*?

    The function retrieves the two values through the provided tools and
    performs the comparison.  It then writes the resulting answer ("yes" or
    "no") to *output_path*.
    """

    purchased_tech_life = get_useful_life_for_category("purchased technology")
    customer_contracts_life = get_useful_life_for_category("customer contracts and relationships")

    if purchased_tech_life is None or customer_contracts_life is None:
        raise RuntimeError("Could not retrieve useful life data for one or both categories.")

    answer = "yes" if purchased_tech_life > customer_contracts_life else "no"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)