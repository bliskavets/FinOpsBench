import argparse
from pathlib import Path

# Import the richer tool-set that operates on the augmented database
from tools_augmented import (
    get_instrument_id_by_name,
    get_date_id_by_text,
    get_instrument_value_by_ids,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # 1. Identify the business constants that describe the information we need
    # ----------------------------------------------------------------------
    instrument_name = "amex airline index"
    start_date_text = "12/31/2013"
    end_date_text = "12/31/2014"

    # ----------------------------------------------------------------------
    # 2. Resolve human-readable identifiers (name / date) into internal IDs
    # ----------------------------------------------------------------------
    instrument_id = get_instrument_id_by_name(instrument_name)
    start_date_id = get_date_id_by_text(start_date_text)
    end_date_id = get_date_id_by_text(end_date_text)

    # ----------------------------------------------------------------------
    # 3. Fetch the two point-in-time numeric values via the ID-based API
    # ----------------------------------------------------------------------
    start_value = get_instrument_value_by_ids(instrument_id, start_date_id)
    end_value = get_instrument_value_by_ids(instrument_id, end_date_id)

    # ----------------------------------------------------------------------
    # 4. Compute the rounded percentage growth using the helper tool
    # ----------------------------------------------------------------------
    growth_pct = calculate_percentage_change(start_value, end_value)

    # ----------------------------------------------------------------------
    # 5. Format the final answer exactly as expected and persist it
    # ----------------------------------------------------------------------
    answer = f"{growth_pct}%"  # e.g. "49%"
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
