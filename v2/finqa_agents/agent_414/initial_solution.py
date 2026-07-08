import argparse, re, json, sys

def extract_numbers(text):
    # regex for dollar amounts with decimal
    pattern = r"\$\s*([0-9]+(?:\.[0-9]+)?)"
    nums = re.findall(pattern, text)
    return [float(n) for n in nums]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario = (
        "net mark-to-market valuation of certain commodity positions recognized in unallocated corporate items $ 32.1 $ 13.9 $ 62.8 as of may 27 , 2018 , "
        "the net notional value of commodity derivatives was $ 238.8 million , of which $ 147.9 million related to agricultural inputs and $ 90.9 million related to energy inputs ."
    )

    nums = extract_numbers(scenario)
    # Expect nums to be [32.1, 13.9, 62.8, 238.8, 147.9, 90.9]
    if len(nums) < 6:
        raise ValueError("Could not extract all necessary numbers from scenario text.")

    net_notional = nums[3]
    agricultural = nums[4]

    portion = agricultural / net_notional * 100
    answer = f"{portion:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
