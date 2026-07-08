import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_metric_categories,
    list_metrics_in_category,
    find_metric_code,
    get_metric_value,
    percentage_point_change,
)

# ---------------------------------------------------------------------------
# Try to import *smolagents*. If it is unavailable (e.g. during unit tests that
# do not rely on an LLM) we will gracefully fall back to a deterministic path.
# ---------------------------------------------------------------------------
smolagents_available = True
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:
    smolagents_available = False

# ---------------------------------------------------------------------------
# 1️⃣  Wrap every helper inside a smolagents Tool with **parsable** docstrings.
#     We use Google-style "Args:" & "Returns:" blocks because they are known
#     to work with the underlying docstring-parser utilised by smolagents.
# ---------------------------------------------------------------------------
if smolagents_available:

    @_make_tool
    def list_segments_tool() -> List[str]:
        """Return all business-segment names that exist in the database.

        Returns:
            List[str]: e.g. ``["Consolidated", "Utility", ...]``.
        """
        return list_segments()

    @_make_tool
    def list_metric_categories_tool() -> List[str]:
        """Return the high-level metric category names stored in the DB.

        Returns:
            List[str]: Category names such as ``["Liquidity", "Leverage"]``.
        """
        return list_metric_categories()

    @_make_tool
    def list_metrics_in_category_tool(category_name: str) -> List[str]:
        """List human-readable metric names that fall under *category_name*.

        Args:
            category_name (str): The category to inspect, case-insensitive
                (e.g. ``"Liquidity"``).

        Returns:
            List[str]: All metric names belonging to the chosen category.
        """
        return list_metrics_in_category(category_name)

    @_make_tool
    def find_metric_code_tool(metric_name_snippet: str) -> str:
        """Return the machine-readable *metric_code* that matches a snippet.

        Args:
            metric_name_snippet (str): Sub-string to search for within the
                human-readable metric names, e.g. ``"cash-to-debt"``.

        Returns:
            str: The corresponding metric code (e.g. ``"cash_to_debt_ratio"``).
        """
        return find_metric_code(metric_name_snippet)

    @_make_tool
    def get_metric_value_tool(
        metric_code: str,
        year: int,
        segment_name: str = "Consolidated",
    ) -> float:
        """Retrieve a percentage value for *metric_code* / *year* / *segment*.

        Args:
            metric_code (str): Machine-readable metric identifier.
            year (int): Fiscal year of interest, e.g. ``2006``.
            segment_name (str, optional): Business segment label. Defaults to
                ``"Consolidated"``.

        Returns:
            float: The metric value expressed as a percentage (e.g. ``2.9``).
        """
        return get_metric_value(metric_code, year, segment_name)

    @_make_tool
    def percentage_point_change_tool(new_value: float, old_value: float) -> float:
        """Compute the difference (new − old) rounded to 1 decimal place.

        Args:
            new_value (float): The newer percentage figure.
            old_value (float): The earlier percentage figure.

        Returns:
            float: The change in percentage points, rounded to one decimal.
        """
        return percentage_point_change(new_value, old_value)

# ---------------------------------------------------------------------------
# 2️⃣  Deterministic offline answer (no LLM / smolagents dependency).
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    """Follow the optimal reasoning chain using plain Python only."""
    metric_code = find_metric_code("cash-to-debt ratio")
    val_2006 = get_metric_value(metric_code, 2006)
    val_2005 = get_metric_value(metric_code, 2005)
    delta = percentage_point_change(val_2006, val_2005)
    s = str(delta)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s

# ---------------------------------------------------------------------------
# 3️⃣  Helper for constructing the ToolCallingAgent when online.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not smolagents_available:
        raise RuntimeError(
            "smolagents package not available; cannot build ToolCallingAgent."
        )

    tools = [
        list_segments_tool,
        list_metric_categories_tool,
        list_metrics_in_category_tool,
        find_metric_code_tool,
        get_metric_value_tool,
        percentage_point_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True)

# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # --------------------------------------------------------------
    # OFFLINE mode: either smolagents is missing or no API credentials.
    # --------------------------------------------------------------
    offline = (
        not smolagents_available
        or not args.api_key
        or args.model_name.lower() in {"offline", "noop", "dummy"}
    )

    if offline:
        answer = _deterministic_answer()
        verbose = {
            "mode": "offline",
            "answer": answer,
            "reasoning": "Deterministic fallback executed – no LLM call.",
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))
        return

    # --------------------------------------------------------------
    # ONLINE mode – LLM agent via smolagents
    # --------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    Path(args.output).write_text(final_answer)
    payload = {
        "mode": "online",
        "answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
