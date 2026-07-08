import argparse
from pathlib import Path

# Import ONLY the high-level tools that an external agent would have available
from tools_augmented import (
    get_entity_id_by_name,
    get_metric_value,
    compute_roi,
    format_percentage,
)

# -----------------------------------------------------------------------------
# Human-written *oracle* implementation of the minimal reasoning chain that an
# agent is expected to discover when interacting with the tools.  The logic is
# purposely kept extremely simple – no trickery, no hidden constants – to serve
# as the ground-truth reference during automated evaluation.
# -----------------------------------------------------------------------------

def solve_question() -> str:
    """Compute the ROI of an investment in O'Reilly Automotive Inc. from
    December 31 2010 to December 31 2011 using ONLY the public tool interface.

    Steps
    -----
    1. Translate the human company name to the internal `entity_id`.
    2. Fetch the cumulative-return metric for the start and end dates.
    3. Feed the two raw numbers into the numeric `compute_roi` helper.
    4. Pretty-print the percentage with `format_percentage`.
    """

    company_name = "O'Reilly Automotive Inc."
    start_label = "december 31 , 2010"
    end_label = "december 31 , 2011"
    metric_name = "cumulative_total_return"

    # 1. Map name → internal id
    entity_id = get_entity_id_by_name(company_name)
    if entity_id is None:
        raise ValueError(f"Entity '{company_name}' not found in synthetic DB")

    # 2. Retrieve the two cumulative values
    start_val = get_metric_value(entity_id, start_label, metric_name)
    end_val = get_metric_value(entity_id, end_label, metric_name)

    if start_val is None or end_val is None:
        raise ValueError("Missing metric rows necessary to compute ROI")

    # 3. Compute ROI as a raw percentage float
    roi_raw = compute_roi(start_val, end_val)

    # 4. Format nicely (nearest whole number + "%")
    return format_percentage(roi_raw)


def main(output_path: str):
    answer = solve_question()
    # Ensure parent directory exists, then persist the answer
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ground-truth solver for the ROI question using augmented tools"
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written"
    )
    args = parser.parse_args()

    main(args.output)
