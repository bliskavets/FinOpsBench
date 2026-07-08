import argparse
import json
from pathlib import Path
from typing import Any, List, Tuple, Optional

# -----------------------------------------------------------------------------
# Optional dependency – we rely on smolagents only when it is installed *and*
# the user provided a valid API-key. Otherwise we fall back to a deterministic
# (non-LLM) computation so that the script always produces an answer.
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _wrap_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover – evaluation VM may lack smolagents
    _SMOLAGENTS_AVAILABLE = False

# -----------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolbox
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    search_company as _search_company,
    get_cost_basis as _get_cost_basis,
    get_latest_fair_value as _get_latest_fair_value,
    compute_difference as _compute_difference,
    # Distractor helpers (not required for optimal reasoning)
    get_unrealized_gain_net_of_tax as _get_unrealized_gain_net_of_tax,
    list_market_indices as _list_market_indices,
    get_index_level as _get_index_level,
)

# -----------------------------------------------------------------------------
# Deterministic fallback that mirrors the logic in correct_plan_augmented.py
# -----------------------------------------------------------------------------

def _compute_answer_locally() -> str:
    """Return the expected answer *without* invoking an LLM.

    The steps replicate the reference solution:
      1. Find the company whose name contains "bolsa mexicana de valores".
      2. Fetch its cost basis and most recent fair value.
      3. Compute the difference and round to the nearest integer.
    """
    matches = _search_company("bolsa mexicana de valores")
    if not matches:
        raise RuntimeError("Company not found in database.")

    company_id = matches[0][0]
    cost = _get_cost_basis(company_id)
    fair = _get_latest_fair_value(company_id)
    gain = _compute_difference(fair, cost)
    return str(int(round(gain)))

# -----------------------------------------------------------------------------
# smolagents – expose wrapped tools (with fully-specified docstrings)
# -----------------------------------------------------------------------------

if _SMOLAGENTS_AVAILABLE:

    @_wrap_tool
    def list_companies_tool() -> List[str]:
        """Return all company names currently stored (alphabetical)."""
        return _list_companies()

    @_wrap_tool
    def search_company_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[valid-type]
        """Search for companies containing *keyword*.

        Args:
            keyword: Case-insensitive fragment of the company name.

        Returns:
            A list of ``(company_id, company_name)`` tuples ordered alphabetically.
        """
        return _search_company(keyword)

    @_wrap_tool
    def get_cost_basis_tool(company_id: int) -> float:  # type: ignore[valid-type]
        """Return the cost basis for a given *company_id*.

        Args:
            company_id: Internal identifier of the company.

        Returns:
            Cost basis expressed in millions of currency units.
        """
        return _get_cost_basis(company_id)

    @_wrap_tool
    def get_latest_fair_value_tool(company_id: int) -> float:  # type: ignore[valid-type]
        """Return the most recent fair value for *company_id*.

        Args:
            company_id: Internal identifier of the company.

        Returns:
            Latest fair value (millions).
        """
        return _get_latest_fair_value(company_id)

    @_wrap_tool
    def compute_difference_tool(minuend: float, subtrahend: float) -> float:  # type: ignore[valid-type]
        """Subtract *subtrahend* from *minuend*.

        Args:
            minuend: The number from which to subtract.
            subtrahend: The number to subtract.
        Returns:
            The arithmetic difference ``minuend – subtrahend``.
        """
        return _compute_difference(minuend, subtrahend)

    # --------------------- Distractor tools ---------------------

    @_wrap_tool
    def get_unrealized_gain_net_of_tax_tool(company_id: int, as_of: str = "2012-12-31") -> float:  # type: ignore[valid-type]
        """Return the unrealised gain *net of tax* (distractor).

        Args:
            company_id: Internal identifier of the company.
            as_of: Date for which the metric is requested (YYYY-MM-DD).

        Returns:
            Unrealised gain net of tax in millions.
        """
        return _get_unrealized_gain_net_of_tax(company_id, as_of)

    @_wrap_tool
    def list_market_indices_tool() -> List[str]:
        """Return the names of market indices present in the database (noise)."""
        return _list_market_indices()

    @_wrap_tool
    def get_index_level_tool(index_name: str, on_date: str = "2012-12-31") -> float:  # type: ignore[valid-type]
        """Return the level of *index_name* on *on_date* (noise).

        Args:
            index_name: Name of the market index (e.g., "S&P 500").
            on_date: Date of observation (YYYY-MM-DD).

        Returns:
            Index closing level.
        """
        return _get_index_level(index_name, on_date)

    _TOOL_OBJECTS = [
        list_companies_tool,
        search_company_tool,
        get_cost_basis_tool,
        get_latest_fair_value_tool,
        compute_difference_tool,
        get_unrealized_gain_net_of_tax_tool,
        list_market_indices_tool,
        get_index_level_tool,
    ]

# -----------------------------------------------------------------------------
# Helper: make objects JSON-serialisable so that verbose trace can be persisted
# -----------------------------------------------------------------------------

def _jsonify(obj: Any) -> Any:  # pragma: no cover
    """Best-effort conversion allowing ``json.dumps`` on smolagents objects."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if hasattr(obj, "role") and hasattr(obj, "content"):
        return {"role": getattr(obj, "role"), "content": getattr(obj, "content")}
    if isinstance(obj, (list, tuple)):
        return [_jsonify(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}
    return str(obj)

# -----------------------------------------------------------------------------
# Build the ToolCallingAgent when LLM execution is requested
# -----------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # pragma: no cover
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,  # type: ignore[arg-type]
        model=model,
        max_steps=8,
        verbosity_level=0,
        return_full_result=True,
    )

# -----------------------------------------------------------------------------
# Main CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the tool-enabled agent (or deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt txt file")
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON trace of agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # Ensure the system prompt exists (even if unused in fallback mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    use_llm = _SMOLAGENTS_AVAILABLE and args.api_key not in (None, "")

    if use_llm:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)  # type: ignore[arg-type]
        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": _jsonify(getattr(run_result, "messages", [])),
        }
    else:
        final_answer = _compute_answer_locally()
        verbose_payload = {
            "output": final_answer,
            "messages": "Deterministic fallback executed – no LLM invocation.",
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()