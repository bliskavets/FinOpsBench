import argparse
import re
import textwrap


def extract_operating_profit_row(table_markdown: str):
    """Return the list of numeric operating-profit values for 2016-2014.

    The markdown table lines are indented in the source string, so we allow
    optional leading whitespace **before** the pipe.
    """
    pattern = re.compile(r"^\s*\|\s*operating profit\b([^\n]+)", re.I | re.M)
    match = pattern.search(table_markdown)
    if not match:
        raise ValueError("Could not find the 'operating profit' row in the table text.")

    # match.group(1) starts with the cell for 2016, followed by 2015 & 2014, all pipe-separated
    cells = match.group(1).strip().split("|")
    numbers = []
    for cell in cells:
        cleaned = re.sub(r"[^0-9-]", "", cell)
        if cleaned:
            numbers.append(int(cleaned))
    if len(numbers) != 3:
        raise ValueError("Expected 3 numeric values for 2016-2014 but got {}".format(len(numbers)))
    return numbers  # [2016, 2015, 2014]


def average(values):
    return int(round(sum(values) / len(values)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Markdown table excerpt from the scenario (indented for readability)
    table_text = textwrap.dedent(
        """
        ||2016|2015|2014|
        |-|-|-|-|
        |net sales|$ 9409|$ 9105|$ 9202|
        |operating profit|1289|1171|1187|
        |operating margin|13.7% ( 13.7 % )|12.9% ( 12.9 % )|12.9% ( 12.9 % )|
        |backlog atyear-end|$ 18900|$ 17400|$ 20300|
        """
    )

    profits = extract_operating_profit_row(table_text)
    result = average(profits)

    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
