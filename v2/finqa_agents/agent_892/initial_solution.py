import argparse, re, sys, json

def extract_first_dollar_amount(line: str):
    """Return the first integer dollar amount found in a line."""
    match = re.search(r"\$\s*([0-9,]+)", line)
    if not match:
        return None
    # remove commas then convert to int
    return int(match.group(1).replace(",", ""))


def compute_percentage_change(beginning: int, ending: int) -> str:
    """Return the percentage change formatted like '31.4%'."""
    change = (ending - beginning) / beginning * 100.0
    # round to one decimal as in the expected answer
    return f"{round(change, 1)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # The full scenario including the table. In a real setting this could be read from a file or API.
    scenario_text = """
welltower inc .
notes to consolidated financial statements is no longer present ( and additional weight may be given to subjective evidence such as our projections for growth ) .
the valuation allowance rollforward is summarized as follows for the periods presented ( in thousands ) : year ended december 31 , 2017 2016 2015 .

----
Table:

|2016|year ended december 31 2017 2016|year ended december 31 2017 2016|year ended december 31 2017|
|-|-|-|-|
|beginning balance|$ 96838|$ 98966|$ 85207|
|expense ( benefit )|30445|-2128 ( 2128 )|13759|
|ending balance|$ 127283|$ 96838|$ 98966|
----

as a result of certain acquisitions , we are subject to corporate level taxes for any related asset dispositions that may occur during the five-year period immediately after such assets were owned by a c corporation ( 201cbuilt-in gains tax 201d ) .
... (truncated for brevity in this snippet) ...
"""

    beginning_balance = None
    ending_balance = None

    for line in scenario_text.splitlines():
        lower_line = line.lower()
        if "|beginning balance" in lower_line:
            beginning_balance = extract_first_dollar_amount(line)
        elif "|ending balance" in lower_line:
            ending_balance = extract_first_dollar_amount(line)

    if beginning_balance is None or ending_balance is None:
        raise ValueError("Could not find necessary balance figures in the scenario text")

    answer = compute_percentage_change(beginning_balance, ending_balance)

    # write answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
