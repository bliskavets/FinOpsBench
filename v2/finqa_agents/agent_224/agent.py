import argparse
import json
import sqlite3
from pathlib import Path
from typing import List, Optional, Dict, Any

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as make_tool

###############################################################################
# Step-0 – Make sure the *augmented* SQLite database exists
###############################################################################
from synthetic_db_generator_augmented import build_database as _build_augmented_db

DB_PATH = Path("synthetic_finance.db")


def _ensure_augmented_database() -> None:
    """Create / upgrade the local SQLite file so that the augmented tables
    (share_classes, authorised_shares, treasury_activity …) are present.
    """

    rebuild_needed = not DB_PATH.exists()

    if not rebuild_needed:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='share_classes';"
            )
            rebuild_needed = cur.fetchone() is None

    if rebuild_needed:
        _build_augmented_db(DB_PATH)


_ensure_augmented_database()

###############################################################################
# Import domain-specific helper functions from tools_augmented.py
###############################################################################
from tools_augmented import (
    list_share_classes,
    get_share_class_id_by_name,
    list_authorized_share_categories,
    get_authorized_shares,
    list_treasury_activity_types,
    get_treasury_activity_shares,
    # Legacy / decoy helpers
    get_legacy_total_authorized_shares,
    get_legacy_treasury_issued_shares,
)

###############################################################################
# Wrap each helper with `@make_tool`, ensuring **Google-style** doc-strings so
# that *smolagents* can auto-generate JSON schemas without errors.
###############################################################################


@make_tool
def list_share_classes_tool() -> List[str]:
    """Return every share-class name that exists in the database.

    Returns:
        list[str]: A list like `["common", "preferred", …]`.
    """

    return list_share_classes()


@make_tool
def get_share_class_id_by_name_tool(name: str) -> Optional[int]:
    """Translate a human-readable share-class *name* to its numeric ID.

    Args:
        name (str): The share-class name – e.g. ``"common"``.

    Returns:
        Optional[int]: The numeric ``share_class_id`` or ``None`` if the class
        is not present.
    """

    return get_share_class_id_by_name(name)


@make_tool
def list_authorized_share_categories_tool() -> List[str]:
    """List every distinct *category* found in the ``authorized_shares`` table.

    Returns:
        list[str]: Category strings such as
        ``["equity_compensation_future_issuance", "employee_stock_purchase_plan"]``.
    """

    return list_authorized_share_categories()


@make_tool
def get_authorized_shares_tool(fiscal_year: int, *, share_class_id: int, category: str) -> Optional[int]:
    """Fetch the authorised-share count for a given key.

    Args:
        fiscal_year (int): Fiscal year of interest (e.g. ``2011``).
        share_class_id (int): Numeric ID of the share class.
        category (str): Category string, for example
            ``"equity_compensation_future_issuance"``.

    Returns:
        Optional[int]: Number of authorised shares, or ``None`` if not found.
    """

    return get_authorized_shares(fiscal_year, share_class_id, category)


@make_tool
def list_treasury_activity_types_tool() -> List[str]:
    """Return every distinct ``activity_type`` present in ``treasury_activity``.

    Returns:
        list[str]: Activity-type strings such as ``["stock_option_exercise", …]``.
    """

    return list_treasury_activity_types()


@make_tool
def get_treasury_activity_shares_tool(
    fiscal_year: int, *, share_class_id: int, activity_type: str
) -> Optional[int]:
    """Sum treasury shares affected by a given activity.

    Args:
        fiscal_year (int): Fiscal year (e.g. ``2011``).
        share_class_id (int): Numeric ID of the share class.
        activity_type (str): Activity type, e.g. ``"stock_option_exercise"``.

    Returns:
        Optional[int]: Total ``shares_affected`` (positive → shares left
        treasury). ``None`` if no matching rows exist.
    """

    return get_treasury_activity_shares(fiscal_year, share_class_id, activity_type)


# ---------------------------------------------------------------------------
# Legacy / decoy tools – included to make the toolset larger, but not required
# for the optimal solution.
# ---------------------------------------------------------------------------


@make_tool
def get_legacy_total_authorized_shares_tool(fiscal_year: int) -> Optional[int]:
    """Return *legacy* authorised-share number (may be outdated).

    Args:
        fiscal_year (int): Fiscal year.

    Returns:
        Optional[int]: Legacy value or ``None`` if missing.
    """

    return get_legacy_total_authorized_shares(fiscal_year)


@make_tool
def get_legacy_treasury_issued_shares_tool(fiscal_year: int) -> Optional[int]:
    """Return *legacy* treasury-issued share count (may be outdated).

    Args:
        fiscal_year (int): Fiscal year.

    Returns:
        Optional[int]: Legacy value or ``None`` if missing.
    """

    return get_legacy_treasury_issued_shares(fiscal_year)

###############################################################################
# Assemble the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name (str): Chat-model identifier passed to ``OpenAIModel``.
        api_key (str | None): OpenAI API key.
        api_base (str | None): Optional custom API base.

    Returns:
        ToolCallingAgent: Configured agent ready for interaction.
    """

    tool_objects: List[Tool] = [
        list_share_classes_tool,
        get_share_class_id_by_name_tool,
        list_authorized_share_categories_tool,
        get_authorized_shares_tool,
        list_treasury_activity_types_tool,
        get_treasury_activity_shares_tool,
        # Decoys
        get_legacy_total_authorized_shares_tool,
        get_legacy_treasury_issued_shares_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent given a system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    verbose_payload: Dict[str, Any] = {
        "final_output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in result.messages
        ],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
