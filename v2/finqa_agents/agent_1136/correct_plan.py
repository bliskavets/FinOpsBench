import argparse
from tools import (
    get_translation_adjustment,
    get_income_tax_translation_effect,
    is_first_greater,
)


def main():
    parser = argparse.ArgumentParser(description="Compute whether 2011 translation adjustment impact exceeded tax effect.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain the raw figures for fiscal 2011 via database-backed tools
    translation_adj = get_translation_adjustment(2011)
    tax_effect = get_income_tax_translation_effect(2011)

    # Step 2 – compare their absolute magnitudes
    greater = is_first_greater(translation_adj, tax_effect)

    # Step 3 – map Boolean result to the required yes/no answer
    answer = "yes" if greater else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()