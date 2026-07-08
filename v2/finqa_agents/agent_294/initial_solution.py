import argparse


def calculate_cfo_effect():
    """Calculate the impact on Cash Flow from Operations (CFO) caused by the change
    in Inventories at LIFO (net) during 2016.

    According to working-capital logic, an increase in inventory consumes cash,
    thereby reducing CFO by the amount of the increase.  Conversely, a decrease
    would release cash and increase CFO.  The values below are taken from the
    company’s disclosure (figures in thousands).
    """
    # Values for Inventories at LIFO – Net (in thousands)
    inventory_lifo_2016 = 4_325_868  # December 31, 2016
    inventory_lifo_2015 = 4_174_768  # January 2, 2016 (end of prior fiscal year)

    # Change (2016 ending balance minus 2015 ending balance)
    change_in_inventory = inventory_lifo_2016 - inventory_lifo_2015  # positive means increase

    # CFO impact: increase in inventory is a use of cash, so negative impact
    cfo_effect = -change_in_inventory
    return cfo_effect  # already in thousands as per disclosure


def main():
    parser = argparse.ArgumentParser(description="Compute CFO effect of inventory change.")
    parser.add_argument("--output", required=True, help="Path to output file for answer")
    args = parser.parse_args()

    answer_value = calculate_cfo_effect()

    # Write answer as string (can be negative) to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()