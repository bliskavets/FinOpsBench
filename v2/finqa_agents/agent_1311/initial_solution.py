import argparse, re, textwrap, json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The scenario description given in the prompt (trimmed only to what is needed)
    scenario_description = textwrap.dedent(
        """
        depreciation 2013 the majority of depreciation relates to road property , including rail , ties , ballast , and other track material .
        depreciation was up 7% ( 7 % ) compared to 2013 .
        a higher depreciable asset base , reflecting higher ongoing capital spending drove the increase .
        depreciation was up 1% ( 1 % ) in 2013 compared to 2012 .
        recent depreciation studies allowed us to use longer estimated service lives for certain equipment , which partially offset the impact of a higher depreciable asset base resulting from larger capital spending in recent years .
        """
    )

    # Find all occurrences like "depreciation was up X%" where X is an integer.
    percentages = [int(p) for p in re.findall(r"depreciation was up\s+(\d+)%", scenario_description, flags=re.IGNORECASE)]

    # Keep only unique occurrences to avoid potential duplicates, then sum them.
    unique_percentages = list(dict.fromkeys(percentages))  # preserves order, removes duplicates
    total_increase = sum(unique_percentages)

    answer = f"{total_increase}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()