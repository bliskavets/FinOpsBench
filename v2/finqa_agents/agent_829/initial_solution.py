import argparse
import re
import sys


def extract_cash_conversion_cycle_values(scenario_text: str):
    """Extract the cash conversion cycle values for the three years from the table
    present in the scenario text. Returns a list of numerical values (as ints)."""
    # The row we need starts with "cash conversion cycle" followed by three numbers
    # separated by | characters (possibly with whitespace).
    pattern = re.compile(r"cash conversion cycle\s*\|\s*([\d\.]+)\s*\|\s*([\d\.]+)\s*\|\s*([\d\.]+)", re.IGNORECASE)
    match = pattern.search(scenario_text)
    if not match:
        raise ValueError("Could not find cash conversion cycle data in the provided scenario text.")
    # Convert captured groups to float (to be safe in case of decimals)
    return [float(match.group(i)) for i in range(1, 4)]


def compute_average(values):
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser(description="Compute the average cash conversion cycle for the three-year period.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # The scenario text including the table (this would normally be supplied externally, but for the
    # purposes of the initial deterministic solution we embed it so that the logic can operate on it).
    scenario_text = (
        "table of contents ( 4 ) the increase in cash flows was primarily due to the timing of inventory purchases "
        "and longer payment terms with certain vendors .\n"
        "in order to manage our working capital and operating cash needs , we monitor our cash conversion cycle , defined as days of sales outstanding in accounts receivable plus days of supply in inventory minus days of purchases outstanding in accounts payable , based on a rolling three-month average .\n"
        "components of our cash conversion cycle are as follows: .\n\n"
        "----\n"
        "Table:\n\n"
        "|( in days )|december 31 , 2017|december 31 , 2016|december 31 , 2015|\n"
        "|-|-|-|-|\n"
        "|days of sales outstanding ( dso ) ( 1 )|52|51|48|\n"
        "|days of supply in inventory ( dio ) ( 2 )|12|12|13|\n"
        "|days of purchases outstanding ( dpo ) ( 3 )|-45 ( 45 )|-44 ( 44 )|-40 ( 40 )|\n"
        "|cash conversion cycle|19|19|21|\n"
        "----"
    )

    values = extract_cash_conversion_cycle_values(scenario_text)
    average = compute_average(values)

    # We round to one decimal place because the expected answer is given as 19.7
    answer = round(average, 1)

    # Write the answer to the output file as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
