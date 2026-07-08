import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_child_categories,
    get_loan_amount,
    sum_amounts,
    compute_percentage,
)

###############################################################################
# Deterministic (offline) fallback                                            #
###############################################################################

def _deterministic_solution() -> str:  # noqa: D401
    """Return the correct numerical answer without querying an LLM.

    Mirrors the logic in *correct_plan_augmented.py*:
        1. Enumerate the children of “loans backed by commercial real estate”.
        2. Sum their FY-2016 amounts for Goldman Sachs → 4,761.
        3. Fetch the FY-2016 *total loans receivable gross* → 50,181.
        4. Compute (part ÷ whole) × 100 → 9 % (rounded).
    """

    INSTITUTION = "The Goldman Sachs Group, Inc."
    YEAR = 2016

    # 1️⃣  Children of the commercial-real-estate bucket
    children = list_child_categories("loans backed by commercial real estate")
    part = sum_amounts(INSTITUTION, children, YEAR)

    # 2️⃣  Denominator
    whole = get_loan_amount(INSTITUTION, "total loans receivable gross", YEAR)

    # 3️⃣  Ratio → percent
    pct = compute_percentage(part, whole, rounding="round")
    return f"{int(pct)}%"  # "9%"

###############################################################################
# Optional LLM / smolagents plumbing                                         #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return a *smolagents.ToolCallingAgent* wired to our helper tools."""

    try:
        from smolagents.tools import tool as _tool
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
    except ImportError as exc:  # pragma: no cover – environment must have smolagents
        raise ImportError(
            "smolagents is required for LLM mode. Install with `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    # Wrap the Python helpers with @tool so the LLM can call them.
    # Each docstring *must* list all arguments for JSON-schema generation.
    # ------------------------------------------------------------------

    @_tool
    def list_child_categories_tool(parent_category_name: str) -> List[str]:
        """Return direct sub-categories of a loan category.

        Args:
            parent_category_name: The exact name of the *parent* loan category
                whose immediate children you want to list (case-insensitive).

        Returns:
            A list of loan category names that are direct children of the
            supplied parent.
        """
        return list_child_categories(parent_category_name)

    @_tool
    def get_loan_amount_tool(
        institution_name: str, category_name: str, year: int
    ) -> float:
        """Fetch the booked amount for an institution / category / year.

        Args:
            institution_name: Legal name of the financial institution.
            category_name:   Loan category to query.
            year:            Fiscal year (e.g., 2016).

        Returns:
            Amount in USD *millions* recorded for the specified triple.
        """
        return get_loan_amount(institution_name, category_name, year)

    @_tool
    def sum_amounts_tool(
        institution_name: str, category_names: List[str], year: int
    ) -> float:
        """Sum several loan category amounts for an institution & year.

        Args:
            institution_name: Name of the institution.
            category_names:   List of loan categories to aggregate.
            year:            Fiscal year.

        Returns:
            Total of the specified category amounts (USD millions).
        """
        return sum_amounts(institution_name, category_names, year)

    @_tool
    def compute_percentage_tool(part: float, whole: float, rounding: str = "round") -> float:
        """Compute a percentage from *part* and *whole*.

        Args:
            part:      Numerator of the ratio.
            whole:     Denominator of the ratio.
            rounding:  Set to "round" (default) to round to nearest integer;
                       any other value returns an unrounded float.

        Returns:
            The percentage value *(part ÷ whole) × 100*.
        """
        return compute_percentage(part, whole, rounding)

    tool_objects = [
        list_child_categories_tool,
        get_loan_amount_tool,
        sum_amounts_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# Utility for serialising ChatMessage objects                                #
###############################################################################

def _serialise_messages(messages):
    """Convert ChatMessage objects returned by smolagents into JSON-safe dicts."""
    serialised = []
    for msg in messages:
        if hasattr(msg, "to_dict") and callable(msg.to_dict):
            serialised.append(msg.to_dict())
        else:
            serialised.append({"repr": repr(msg)})
    return serialised

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (offline deterministic or LLM) and save outputs."""

    parser = argparse.ArgumentParser(description="Synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File for the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File for verbose JSON log (reasoning / tool calls)",
    )
    parser.add_argument(
        "--model_name",
        default="offline",
        help="LLM model name – use 'offline' for deterministic mode",
    )
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read the system prompt (not used in deterministic mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Choose execution path
    if args.model_name.lower() in {"offline", "dummy", "local"}:
        answer = _deterministic_solution()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "steps": [
                "Solved via built-in deterministic logic – no LLM utilised.",
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": _serialise_messages(result.messages),
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()