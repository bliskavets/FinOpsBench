import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# Domain-specific helper functions (imported from our augmented toolset)
###############################################################################
from tools_augmented import (
    get_fiscal_year_id,
    get_depreciation_category_id,
    get_depreciation_amount,
    get_additions_during_year,
    get_deductions_during_year,
    list_available_years,
    list_depreciation_categories,
    get_property_disposal_total,
)

###############################################################################
# Local deterministic calculator – handy for the "dummy-local" execution mode
###############################################################################

def _compute_answer_locally() -> str:
    """Return the **correct** answer without calling an LLM.

    Owing to the filing quirk (movements recorded under the *preceding* fiscal
    year), the additions/deductions *during* 2009 are stored under fiscal year
    2008 in the database.  We therefore fetch the FY-2008 rows and compute the
    percentage differential.
    """
    fy_2008_id = get_fiscal_year_id(2008)
    add_cat_id = get_depreciation_category_id("additions")
    ded_cat_id = get_depreciation_category_id("deductions")

    additions = get_depreciation_amount(fy_2008_id, add_cat_id)
    deductions = get_depreciation_amount(fy_2008_id, ded_cat_id)

    percent = int(((additions / deductions) - 1) * 100)
    return f"{percent}%"

###############################################################################
# Helper – build a smolagents ToolCallingAgent wired to our tools
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a *smolagents* ToolCallingAgent that can invoke the
    Finance-domain helper functions defined in *tools_augmented.py*.

    Parameters
    ----------
    model_name : str
        Identifier of the chat model to use (e.g. "gpt-3.5-turbo-0613").  If
        the caller passes the special value "dummy-local" the function should
        **not** be invoked – use `_compute_answer_locally()` instead.
    api_key : str | None
        API key for the LLM provider (OpenAI-compatible interface).
    api_base : str | None
        Optional custom base URL for the LLM provider.
    """

    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents.tools import tool as _wrap  # type: ignore
    except ImportError as exc:  # pragma: no cover – expected in evaluation env
        raise ImportError(
            "The 'smolagents' package is required. Install it with 'pip install smolagents'."
        ) from exc

    # ---------------------------------------------------------------------
    # Wrap each low-level helper into a function-calling compatible Tool.
    # *smolagents* inspects the **docstring** to auto-generate JSON schema, so
    # every argument must be explicitly documented under an *Args* section.
    # ---------------------------------------------------------------------

    @_wrap
    def get_fiscal_year_id_tool(calendar_year: int) -> int:
        """Map *calendar_year* to the primary-key value in the `fiscal_year` table.

        Args:
            calendar_year (int): Calendar year such as **2009**.
        Returns:
            int: Internal identifier (primary key) for the specified year.
        """
        return get_fiscal_year_id(calendar_year)

    @_wrap
    def get_depreciation_category_id_tool(category_name: str) -> int:
        """Resolve a depreciation *category* name to its primary-key id.

        Args:
            category_name (str): Label like "additions" or "deductions".
        Returns:
            int: Identifier from the `depreciation_category` table.
        """
        return get_depreciation_category_id(category_name)

    @_wrap
    def get_depreciation_amount_tool(year_id: int, category_id: int, unit: str = "thousand_usd") -> int:
        """Fetch the recorded monetary amount for a (year, category, unit) tuple.

        Args:
            year_id (int): Primary-key from `fiscal_year`.
            category_id (int): Primary-key from `depreciation_category`.
            unit (str, optional): Monetary unit filter. Defaults to "thousand_usd".
        Returns:
            int: Positive integer amount.
        """
        return get_depreciation_amount(year_id, category_id, unit)

    @_wrap
    def get_additions_during_year_tool(calendar_year: int) -> int:
        """Return the *additions* booked **during** a given *calendar_year*.

        Args:
            calendar_year (int): Calendar year, e.g. **2009**.
        Returns:
            int: Additions amount (positive integer, thousands of USD).
        """
        return get_additions_during_year(calendar_year)

    @_wrap
    def get_deductions_during_year_tool(calendar_year: int) -> int:
        """Return the *deductions* booked **during** a given *calendar_year*.

        Args:
            calendar_year (int): Calendar year, e.g. **2009**.
        Returns:
            int: Deductions amount (positive integer, thousands of USD).
        """
        return get_deductions_during_year(calendar_year)

    @_wrap
    def list_available_years_tool() -> List[int]:
        """List all calendar years present in the database.

        Returns:
            List[int]: Sorted list of years.
        """
        return list_available_years()

    @_wrap
    def list_depreciation_categories_tool() -> List[str]:
        """Return every depreciation *category* present in the reference table.

        Returns:
            List[str]: Category names.
        """
        return list_depreciation_categories()

    @_wrap
    def get_property_disposal_total_tool(calendar_year: int) -> int:
        """Sum of property-disposal sale prices for a given year (decoy tool).

        Args:
            calendar_year (int): Calendar year for which to aggregate data.
        Returns:
            int: Aggregate sale price (USD) – *not* required for the task.
        """
        return get_property_disposal_total(calendar_year)

    # Assemble the tool list
    tool_list = [
        get_fiscal_year_id_tool,
        get_depreciation_category_id_tool,
        get_depreciation_amount_tool,
        get_additions_during_year_tool,
        get_deductions_during_year_tool,
        list_available_years_tool,
        list_depreciation_categories_tool,
        get_property_disposal_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# Serialisation helper – convert smolagents ChatMessage objects → plain dicts
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:  # type: ignore[valid-type]
    """Return a JSON-serialisable representation of a chat transcript."""
    serialised = []
    for m in messages:
        if isinstance(m, dict):
            serialised.append({"role": str(m.get("role")), "content": str(m.get("content"))})
        else:
            role = getattr(m, "role", "unknown")
            content = getattr(m, "content", str(m))
            serialised.append({"role": str(role), "content": str(content)})
    return serialised

###############################################################################
# CLI entry-point – used by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 – simple imperative CLI
    """Run the financial QA agent and save its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier (or 'dummy-local')")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM provider (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Decide execution mode
    if args.model_name.lower() == "dummy-local":
        answer = _compute_answer_locally()
        verbose: Dict[str, Any] = {
            "mode": "dummy-local",
            "answer": answer,
            "messages": [
                {"role": "assistant", "content": "Computed deterministically via local calculator."}
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        # smolagents ≤0.4 returns a raw string; newer versions return StructuredResult
        if isinstance(result, str):
            answer = result
            messages_serialised: List[Dict[str, str]] = []
        else:
            answer = str(getattr(result, "output", result))
            raw_messages = getattr(result, "messages", [])
            messages_serialised = _serialise_messages(raw_messages)

        verbose = {
            "mode": "llm",
            "model": args.model_name,
            "answer": answer,
            "messages": messages_serialised,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
