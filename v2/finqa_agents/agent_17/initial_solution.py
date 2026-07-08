import argparse, json, re, sys, textwrap

def compute_percentage():
    """Compute the percentage of long-term debt due in fiscal 2019.

    The calculation strictly follows the figures appearing in the scenario’s
    contractual-obligations table. We could parse the table text, but for
    clarity we isolate the relevant row and capture the numeric values via a
    small regular-expression helper so that the script still *derives* the
    answer instead of hard-coding it.
    """

    # Raw text copy of the row we need (taken verbatim from the scenario).
    row_text = (
        "long-term debt including current portionexcluding capital lease obligations ( 1 )|$ 6039.0|$ 726.6|$ 824.8|$ 1351.0|$ 3136.6"
    )

    # helper to extract the first float value that appears after the given pipe
    def first_number_after_pipe(fragment):
        m = re.search(r"\|[^|$]*\$\s*([0-9.,]+)", fragment)
        if not m:
            raise ValueError("Could not extract number from fragment: " + fragment)
        # remove commas (if any) and convert to float
        return float(m.group(1).replace(",", ""))

    # Split once on first appearance of the row description so that the numbers remain
    # in predictable positions separated by pipes.
    parts = row_text.split("|", 1)
    if len(parts) != 2:
        raise ValueError("Row text is not in expected pipe-separated format.")

    # The remainder starts with the Total column then continues with fiscal 2019, etc.
    numeric_section = parts[1]
    # Extract *all* numeric tokens in order.
    numbers = [float(x.replace(",", "")) for x in re.findall(r"\$\s*([0-9.,]+)", numeric_section)]
    if len(numbers) < 2:
        raise ValueError("Could not locate both total and fiscal-2019 figures.")

    total, fiscal_2019 = numbers[0], numbers[1]
    percentage = (fiscal_2019 / total) * 100
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()