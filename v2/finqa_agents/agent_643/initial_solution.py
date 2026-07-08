import argparse
import json

TABLE = {
    2012: {
        'beginning balance': 1375,
        'increases related to tax positions taken during a prior year': 340,
        'decreases related to tax positions taken during a prior year': -107,
        'increases related to tax positions taken during the current year': 467,
        'decreases related to settlements with taxing authorities': -3,
        'decreases related to expiration of statute of limitations': -10,
        'ending balance': 2062
    },
    2011: {
        'beginning balance': 943,
        'increases related to tax positions taken during a prior year': 49,
        'decreases related to tax positions taken during a prior year': -39,
        'increases related to tax positions taken during the current year': 425,
        'decreases related to settlements with taxing authorities': 0,
        'decreases related to expiration of statute of limitations': -3,
        'ending balance': 1375
    },
    2010: {
        'beginning balance': 971,
        'increases related to tax positions taken during a prior year': 61,
        'decreases related to tax positions taken during a prior year': -224,
        'increases related to tax positions taken during the current year': 240,
        'decreases related to settlements with taxing authorities': -102,
        'decreases related to expiration of statute of limitations': -3,
        'ending balance': 943
    }
}

def compute_change(year1: int, year2: int) -> int:
    """Compute difference in ending balance between two years (year1 - year2)."""
    end1 = TABLE[year1]['ending balance']
    end2 = TABLE[year2]['ending balance']
    return end1 - end2


def main():
    parser = argparse.ArgumentParser(description="Compute aggregate change in ending balance of gross unrecognized tax benefits between two years.")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    change = compute_change(2012, 2011)

    # write as plain string
    with open(args.output, 'w') as f:
        f.write(str(change))

if __name__ == "__main__":
    main()
