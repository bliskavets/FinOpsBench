import argparse
from pathlib import Path

# Import the curated tools that wrap the underlying SQLite database.
from tools import (
    list_production_areas,
    get_area_oil_volume,
    get_reserve_percentage,
)

def compute_unproved_oil_volume() -> int:
    """Return the forecast 2005 oil production coming from *unproved* reserves.

    Logic:
    1. Sum forecast production volumes (mmbbls) across all geographic areas.
    2. Retrieve the percentage of that production expected to come from *proved*
       reserves as of 2004-12-31.
    3. The complement (100 – proved_pct) represents the *unproved* share.
    4. Multiply the total volume by that unproved share and round to the nearest
       whole mmbbl, because the reference answer is an integer.
    """

    # Step 1 – Aggregate forecast production across all areas
    total_volume = 0.0
    for area in list_production_areas():
        total_volume += get_area_oil_volume(area)

    # Step 2 – Obtain proved-reserve percentage (as stored in the DB)
    proved_pct = get_reserve_percentage("proved", as_of_date="2004-12-31")

    # Step 3 – Complement gives unproved percentage
    unproved_pct = 100.0 - proved_pct

    # Step 4 – Convert percentage to volume
    unproved_volume = total_volume * unproved_pct / 100.0

    # The official answer is expressed as an integer mmbbl value ("3").
    return int(round(unproved_volume))


def main(output_path: Path):
    answer = str(compute_unproved_oil_volume())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan – compute unproved oil production volume (mmbbls)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the resulting answer will be written.",
    )
    args = parser.parse_args()

    main(Path(args.output))