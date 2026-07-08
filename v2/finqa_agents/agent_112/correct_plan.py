import argparse
from pathlib import Path
import os

from tools import get_liability_balance, format_percentage


def main():
    """Derive the required ratio using the abstraction tools.

    Steps (multi-hop):
    1. Retrieve liability balances for 2011 and 2010 via two separate calls to
       `get_liability_balance` (database abstraction).
    2. Pass both numbers to `format_percentage` to compute and nicely format
       the ratio (2011 as a percentage of 2010).
    3. Persist the answer to the file path supplied by `--output`.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ---- Hop 1 & 2: Acquire the needed numbers from the DB via tools ----
    liability_2011 = get_liability_balance(2011)
    liability_2010 = get_liability_balance(2010)

    # ---- Hop 3: Derive the final percentage using the helper tool ----
    answer = format_percentage(liability_2011, liability_2010)

    # ---- Output ----
    out_path = Path(args.output)
    if out_path.parent:
        os.makedirs(out_path.parent, exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also echo to stdout for convenience when running the script directly
    print(answer)


if __name__ == "__main__":
    main()