import argparse

from tools import get_effective_tax_rate, calculate_percentage_point_change


def main(output_path: str) -> str:
    """Compute the percentage-point change in effective tax rate from 2015 to 2016
    using the helper tools defined in tools.py and write the answer to *output_path*.

    Returns
    -------
    str
        The formatted answer (e.g., "1.7%") so that other Python modules can
        import and reuse this function programmatically.
    """
    # 1) Fetch individual GAAP effective tax rates for the two years of interest.
    rate_2016 = get_effective_tax_rate(2016)  # 28.9
    rate_2015 = get_effective_tax_rate(2015)  # 27.2

    # 2) Calculate the percentage-point change using the dedicated tool.
    answer = calculate_percentage_point_change(rate_2016, rate_2015)  # -> "1.7%"

    # 3) Persist the answer to the requested file so the evaluation harness can read it.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan script to solve the task.")
    parser.add_argument(
        "--output", required=True, help="File path where the final answer should be written"
    )
    args = parser.parse_args()

    main(args.output)
