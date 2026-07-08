import argparse
from typing import List

from tools_augmented import (
    list_fiscal_years,
    get_position_type_id,
    get_classification_stage_id,
    get_position_value_by_id,
    compute_average,
)


def main(output_path: str):
    """Compute the average net loss on commodity positions reclassified from
    unallocated corporate items to segment operating profit for fiscal years
    2017–2019 using the augmented tool set.
    """

    # 1. Identify the fiscal years we care about.
    years: List[int] = list_fiscal_years(2017, 2019)

    # 2. Resolve internal identifiers for the position type and classification stage
    #    that correspond to the metric of interest.
    position_type_id: int = get_position_type_id("net_loss_reclassified")
    stage_id: int = get_classification_stage_id("segment_operating_profit")

    # 3. Gather the metric value for each fiscal year.
    yearly_values: List[float] = [
        get_position_value_by_id(year, position_type_id, stage_id) for year in years
    ]

    # 4. Compute the arithmetic mean of the collected values.
    average_value: float = compute_average(yearly_values)

    # 5. Format the answer to one decimal place to match expected output.
    answer_str: str = f"{round(average_value, 1)}"

    # 6. Persist the answer.
    with open(output_path, "w") as file:
        file.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan using augmented tools to solve the financial task"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the final answer will be written",
    )
    args = parser.parse_args()
    main(args.output)
