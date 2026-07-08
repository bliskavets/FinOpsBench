import argparse, re, json, sys, math, textwrap

def extract_numbers(text):
    # regex floats like 22.8 or 16.5 or 6.3
    numbers = re.findall(r"(\d+\.\d+)", text)
    return [float(n) for n in numbers]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    # Scenario description (truncated to the part we need)
    scenario = textwrap.dedent(
        """
        as of december 31 , 2015 , citi 2019s home equity loan portfolio of $ 22.8 billion consisted of $ 6.3 billion of fixed-rate home equity loans and $ 16.5 billion of loans extended under home equity lines of credit ( revolving helocs ).
        """
    )

    # Extract the three numbers 22.8, 6.3, 16.5 (order may vary)
    nums = extract_numbers(scenario)
    if len(nums) < 3:
        raise ValueError("Failed to extract all required numbers from the scenario description.")

    # Identify total portfolio and heloc amount.
    # We know the largest is total (22.8) and one of the others represents heloc (16.5)
    total = max(nums)
    # heloc amount is the second largest
    heloc = sorted(nums)[-2]

    percentage = heloc / total * 100
    # Round to whole number as in answer format
    rounded_percentage = round(percentage)
    answer = f"{rounded_percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()