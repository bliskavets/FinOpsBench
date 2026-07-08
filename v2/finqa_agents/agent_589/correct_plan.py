import argparse
from tools import (
    get_ending_unrecognized_tax_benefit,
    get_settlement_adjustment,
)

def main():
    parser = argparse.ArgumentParser(description="Compute ending unrecognized tax benefits for 2015 excluding settlements.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step-1: Retrieve the figures that are explicitly reported in the roll-forward
    ending_with_settlements = get_ending_unrecognized_tax_benefit(2015)  # 364
    settlement_impact = get_settlement_adjustment(2015)                  # -17

    # Step-2: Remove the effect of settlements
    # (because the reported ending balance ALREADY includes the negative impact
    #  of settlements, we simply add the settlement back, i.e. subtract the
    #  negative number)
    ending_without_settlements = ending_with_settlements - settlement_impact

    answer = str(int(ending_without_settlements))  # "381"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
