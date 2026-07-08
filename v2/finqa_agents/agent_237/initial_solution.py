import argparse
import re
import textwrap

# Full scenario with table copied from the prompt (the agent will not see it, but we, as the
# synthetic-environment designer, can hard-code it here so the script can reason over it).
SCENARIO = textwrap.dedent(
    """
    a valuation allowance is provided against deferred tax assets when it is more likely than not that some portion or all of the deferred tax assets will not be realized .
    changes to our valuation allowance during the year ended december 31 , 2017 , the 2016 fiscal transition period and the years ended may 31 , 2016 and 2015 are summarized below ( in thousands ) : .

    ----
    Table:

    |balance at may 31 2014|$ -7199 ( 7199 )|
    |-|-|
    |utilization of foreign net operating loss carryforwards|3387|
    |other|-11 ( 11 )|
    |balance at may 31 2015|-3823 ( 3823 )|
    |allowance for foreign income tax credit carryforward|-7140 ( 7140 )|
    |allowance for domestic net operating loss carryforwards|-4474 ( 4474 )|
    |allowance for domestic net unrealized capital loss|-1526 ( 1526 )|
    |release of allowance of domestic capital loss carryforward|1746|
    |other|98|
    |balance at may 31 2016|-15119 ( 15119 )|
    |allowance for domestic net operating loss carryforwards|-1504 ( 1504 )|
    |release of allowance of domestic net unrealized capital loss|12|
    |balance at december 31 2016|-16611 ( 16611 )|
    |allowance for foreign net operating loss carryforwards|-6469 ( 6469 )|
    |allowance for domestic net operating loss carryforwards|-3793 ( 3793 )|
    |allowance for state credit carryforwards|-685 ( 685 )|
    |rate change on domestic net operating loss and capital loss carryforwards|3868|
    |utilization of foreign income tax credit carryforward|7140|
    |balance at december 31 2017|$ -16550 ( 16550 )|
    ----
    """
)

def extract_first_int(cell: str) -> int:
    """Given a table cell text, extract the first signed integer (e.g., '-7199')."""
    match = re.search(r"[-+]?[0-9]+", cell.replace(",", ""))
    if not match:
        raise ValueError(f"No integer found in cell: {cell}")
    return int(match.group())

def get_balance(label: str) -> int:
    """Return the numeric balance corresponding to a specific row label."""
    # Build a regex that captures everything between the label and the next pipe, then pull first int.
    pattern = rf"\|{re.escape(label)}\|([^|]+)\|"  # match up to next '|'
    m = re.search(pattern, SCENARIO, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Row with label '{label}' not found")
    cell = m.group(1)
    return extract_first_int(cell)

def compute_net_change_2014_to_2015() -> int:
    bal_2014 = get_balance("balance at may 31 2014")
    bal_2015 = get_balance("balance at may 31 2015")
    return bal_2015 - bal_2014

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File in which to write the answer")
    args = parser.parse_args()

    net_change = compute_net_change_2014_to_2015()

    # Write the answer as plain string (without any extra formatting)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()