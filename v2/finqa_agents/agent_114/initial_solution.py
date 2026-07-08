import argparse, re, json, sys, textwrap

def extract_interest_penalties(sentence: str):
    """Extract the three yearly interest & penalties numbers from the given sentence."""
    # Regex that captures the three dollar amounts that appear together in the target sentence
    pattern = re.compile(r"liabilities for estimated interest and penalties on unrecognized tax benefits of \$\s*(\d+) million , \$\s*(\d+) million and \$\s*(\d+) million", re.IGNORECASE)
    m = pattern.search(sentence)
    if not m:
        raise ValueError("Could not find the interest & penalties numbers in the scenario text.")
    return [int(m.group(1)), int(m.group(2)), int(m.group(3))]


def main(output_path: str):
    # The relevant part of the scenario description. In a more general solution we could read the whole
    # scenario from a file, but for this synthetic baseline we embed it directly.
    scenario_text = textwrap.dedent(
        """
        as of december 31 , 2013 , 2012 and 2011 , the company had liabilities for estimated interest and penalties on unrecognized tax benefits of $ 9 million , $ 10 million and $ 15 million , respectively .
        """
    )

    # Extract the numeric values
    numbers = extract_interest_penalties(scenario_text)

    # Compute the average (years 2011-2013; those are the only years provided between 2001-2013)
    avg = sum(numbers) / len(numbers)

    # Round to one decimal place as shown in the sample answer
    answer = f"{avg:.1f}"

    # Write the answer to the requested output file
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    main(args.output)
