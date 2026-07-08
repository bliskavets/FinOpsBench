import argparse
import os
import sqlite3
from random import randint, choice, seed


def create_augmented_db(db_path: str, random_seed: int = 42):
    """Create a more complex SQLite database than the basic one.

    The schema deliberately splits information across category / sub-category
    so that an agent needs several hops to obtain the final answer.  A handful
    of distracting rows are also inserted.

    Table created
    -------------
    facility_counts(
        category TEXT,
        subcategory TEXT,
        count INTEGER,
        PRIMARY KEY (category, subcategory)
    )
    """

    # Make sure the parent directory exists so sqlite can write the file
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean up any old leftovers so re-running the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS facility_counts")

    cur.execute(
        """
        CREATE TABLE facility_counts (
            category TEXT NOT NULL,
            subcategory TEXT NOT NULL,
            count INTEGER NOT NULL,
            PRIMARY KEY (category, subcategory)
        )
        """
    )

    # Deterministic randomness for reproducibility
    seed(random_seed)

    # --- Core facts needed for the task -----------------------------------
    core_rows = [
        ("mills", "containerboard", 4),  # 4 containerboard mills
        # corrugated manufacturing operations are split across two sub-types
        ("corrugated", "plants", 37),     # 37 corrugated plants
        ("corrugated", "sheet_plants", 7) # 7 sheet plants
    ]

    # --- Distractor / noise rows ------------------------------------------
    # Extra mill types
    noise_rows = [
        ("mills", "kraft_paper", 2),
        ("mills", "specialty", 1),
        # Additional corrugated-related but *not* counted for the answer
        ("corrugated", "warehouses", 5),
        ("corrugated", "distribution_centers", 9),
        # Completely unrelated facilities
        ("design_centers", "regional", 6),
        ("headquarters", "leased", 1),
    ]

    # Add a handful of random noise categories to increase table size
    extra_categories = [
        ("timberland_leases", f"batch_{i}", randint(3, 20)) for i in range(3)
    ]

    all_rows = core_rows + noise_rows + extra_categories

    cur.executemany(
        "INSERT INTO facility_counts (category, subcategory, count) VALUES (?, ?, ?)",
        all_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
