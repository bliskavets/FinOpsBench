import argparse
import re


def parse_segment_income(text: str):
    """Extract the *table* values for segment income 2019 and 2018.

    In the disclosure the same phrase «segment income» appears in the narrative
    section as well (e.g. «segment income increased $ 82.6 million …»).  To make
    sure we exclusively pick the numbers coming from the markdown-formatted
    table we look for a pattern that *starts with a vertical bar* ─ i.e. a real
    table row.
    """
    # Regex explanation (verbose for clarity):
    #   ^\s*\|          – beginning of the line (optionally indented) followed by a pipe
    #   \s*segment income\s*\| – the literal label inside the cell and another pipe
    #   ([^|$]*)           – first cell content (2019 value) up to the next '|'
    #   \|([^|$]*)\|      – second cell content (2018 value) up to the next '|'
    #   re.MULTILINE so ^ refers to each line
    table_row_regex = re.compile(
        r"^\s*\|\s*segment income\s*\|([^|]+)\|([^|]+)\|",
        re.IGNORECASE | re.MULTILINE,
    )

    m = table_row_regex.search(text)
    if not m:
        raise ValueError("Segment income row not found in the provided text")

    raw_2019, raw_2018 = m.group(1), m.group(2)

    def _clean(num_str: str) -> float:
        # remove dollar signs, commas and whitespace and convert to float
        return float(num_str.replace("$", "").replace(",", "").strip())

    return _clean(raw_2019), _clean(raw_2018)


def compute_percentage_change(new: float, old: float) -> float:
    """Compute percentage change from *old* to *new* (standard definition)."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in segment income.")
    parser.add_argument("--output", required=True, help="Output file path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # In a benchmark setting the *entire* scenario text will be injected
    # into the agent; for this step we embed the sample so the script is
    # completely self-contained and executable.
    # ------------------------------------------------------------------
    scenario_text = """
|( in millions )|year ended september 30 , 2019|year ended september 30 , 2018|
|-|-|-|
|net sales|$ 18289.0|$ 16285.1|
|segment income|$ 1790.2|$ 1707.6|
    """

    seg_2019, seg_2018 = parse_segment_income(scenario_text)
    pct_change = compute_percentage_change(seg_2019, seg_2018)

    answer = f"{pct_change:.2f}%"  # round to two decimal places

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()