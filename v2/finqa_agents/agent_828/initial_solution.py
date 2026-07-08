import argparse, re, json, sys, math

def extract_amount(pattern: str, text: str) -> float:
    """Find first amount of form $ X million matching pattern"""
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Unable to find pattern: {pattern}")
    return float(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Scenario description provided in the prompt (truncated to the relevant sentences for brevity)
    scenario = (
        "the fair value of these performance share units at july 1 , 2011 was $ 8.6 million . "
        "of this amount , $ 7.3 million relates to post-merger services and will be recognized ratably over the remaining service period through 2013 ."
    )

    # 1. Extract the total fair value at July 1, 2011
    total_pattern = r"fair value .*? was \$\s*([0-9]+(?:\.[0-9]+)?)\s+million"
    total_value = extract_amount(total_pattern, scenario)

    # 2. Extract the portion that relates to post-merger services
    post_merger_pattern = r"of this amount\s*,? \$\s*([0-9]+(?:\.[0-9]+)?)\s+million"
    post_merger_value = extract_amount(post_merger_pattern, scenario)

    # 3. Compute percentage
    percentage = (post_merger_value / total_value) * 100
    # Round to one decimal place as in the provided answer (84.9%)
    percentage_str = f"{percentage:.1f}%"

    # Write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()