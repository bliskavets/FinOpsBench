import argparse, re, json, sys

def extract_repurchase_limits(text):
    """Extract numeric values for repurchase authorizations (in billions)."""
    pattern = re.compile(r"up to \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", re.IGNORECASE)
    return [float(m) for m in pattern.findall(text)]


def compute_percent_reduction(old, new):
    reduction = old - new
    percent = (reduction / old) * 100
    # Round to one decimal as in expected answer (16.7%)
    return round(percent, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description (excerpt relevant to repurchase programs)
    scenario_text = (
        "in february 2014 , 3m 2019s board of directors authorized the repurchase of up to $ 12 billion "
        "of 3m 2019s outstanding common stock , with no pre-established end date . "
        "in february 2016 , 3m 2019s board of directors replaced the company 2019s february 2014 repurchase program "
        "with a new repurchase program . this new program authorizes the repurchase of up to $ 10 billion of 3m 2019s outstanding common stock , with no pre-established end date." )

    limits = extract_repurchase_limits(scenario_text)
    if len(limits) < 2:
        print("Could not extract both limits from text", file=sys.stderr)
        sys.exit(1)

    # Assuming the earlier (larger) authorization is the old value
    old_limit = max(limits)  # 12
    new_limit = min(limits)  # 10

    percent_reduction = compute_percent_reduction(old_limit, new_limit)
    answer = f"{percent_reduction}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()