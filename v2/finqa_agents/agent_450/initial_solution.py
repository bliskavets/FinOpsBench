import argparse, re, sys, json, textwrap

def extract_fair_values(text: str):
    """Return tuple (fv_2018, fv_2017) as floats if found, else raise."""
    # Normalise whitespace
    clean = re.sub(r"\s+", " ", text.lower())
    # Regex tries to capture the two numbers that precede the word 'billion' in the sentence
    pattern = re.compile(
        r"fair value of derivative receivables[^.]*?were \$ *([\d.]+) *billion and \$ *([\d.]+) *billion[^.]*?2018[^0-9]*2017",
        re.IGNORECASE,
    )
    m = pattern.search(clean)
    if m:
        fv_2018 = float(m.group(1))
        fv_2017 = float(m.group(2))
        return fv_2018, fv_2017
    # If first pattern fails, attempt alternative with reversed year wording
    pattern_rev = re.compile(
        r"fair value of derivative receivables[^.]*?were \$ *([\d.]+) *billion and \$ *([\d.]+) *billion[^.]*?2017[^0-9]*2018",
        re.IGNORECASE,
    )
    m = pattern_rev.search(clean)
    if m:
        fv_2017 = float(m.group(1))
        fv_2018 = float(m.group(2))
        return fv_2018, fv_2017
    raise ValueError("Could not locate fair value numbers in the provided text")


def main():
    parser = argparse.ArgumentParser(description="Initial solution for derivative receivables question")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario text (trimmed to what's needed)
    scenario_text = textwrap.dedent(
        """
        the fair value of derivative receivables reported on the consolidated balance sheets were $ 54.2 billion and $ 56.5 billion at december 31 , 2018 and 2017 , respectively .
        """
    )

    fv_2018, fv_2017 = extract_fair_values(scenario_text)

    answer = "yes" if fv_2018 > fv_2017 else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
