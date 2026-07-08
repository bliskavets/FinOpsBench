import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents is optional.  If it (or an actual LLM) is unavailable we fall
# back to a deterministic, non-LLM "stub" path so that the entire repository
# can be executed offline (e.g. in CI) without external API calls.
# ---------------------------------------------------------------------------
USE_STUB_MODEL: bool = False
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline / CI mode
    USE_STUB_MODEL = True

# ---------------------------------------------------------------------------
# Business-logic lives in tools_augmented.py.  We import the PURE-PYTHON helper
# functions regardless of whether smolagents is available.  If smolagents *is*
# present we expose each helper as an LLM-callable tool via the @_make_tool
# decorator; otherwise we use them directly in the deterministic stub.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_plan_ids_by_approval,
    get_plan_name,
    get_number_issued,
    get_number_remaining,
    list_metric_codes,
    compute_remaining_portion,
    get_number_cancelled,
    get_number_exercised,
)

# ---------------------------------------------------------------------------
# TOOL WRAPPERS (only when smolagents is available)
# ---------------------------------------------------------------------------
if not USE_STUB_MODEL:

    @_make_tool  # type: ignore
    def get_plan_ids_by_approval_tool(approval_type: str) -> List[int]:
        """Return IDs of plans whose *approval_type* matches the argument.

        Args:
            approval_type: A case-insensitive text such as "security_holders".

        Returns:
            A list of plan IDs whose ``approval_type`` exactly matches the
            provided string after normalisation.
        """
        return get_plan_ids_by_approval(approval_type)

    @_make_tool  # type: ignore
    def get_plan_name_tool(plan_id: int) -> Optional[str]:
        """Return the human-readable name of a plan.

        Args:
            plan_id: Numeric identifier of the plan (primary key).

        Returns:
            The ``plan_name`` if the ID exists, otherwise ``None``.
        """
        return get_plan_name(plan_id)

    @_make_tool  # type: ignore
    def get_number_issued_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
        """Return *column (a)* – securities issued – for a plan & year.

        Args:
            plan_id: Target plan identifier.
            fiscal_year: Four-digit fiscal year (e.g. 2018).

        Returns:
            Count of securities issued, or ``None`` if unavailable.
        """
        return get_number_issued(plan_id, fiscal_year)

    @_make_tool  # type: ignore
    def get_number_remaining_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
        """Return *column (c)* – securities remaining – for a plan & year.

        Args:
            plan_id: Target plan identifier.
            fiscal_year: Four-digit fiscal year (e.g. 2018).

        Returns:
            Count of securities still available for issuance, or ``None``.
        """
        return get_number_remaining(plan_id, fiscal_year)

    @_make_tool  # type: ignore
    def list_metric_codes_tool(plan_id: int, fiscal_year: int) -> List[str]:
        """List all metric codes stored for a plan in a given year.

        Args:
            plan_id: Target plan identifier.
            fiscal_year: Four-digit fiscal year.

        Returns:
            A list of metric-code strings (e.g. ``["NUM_ISSUED", "WAE_PRICE"]``).
        """
        return list_metric_codes(plan_id, fiscal_year)

    @_make_tool  # type: ignore
    def compute_remaining_portion_tool(number_issued: int, number_remaining: int) -> str:
        """Compute remaining-to-total securities ratio as a percentage.

        Args:
            number_issued: Securities already issued (*column a*).
            number_remaining: Securities still available (*column c*).

        Returns:
            Percentage string with one decimal place (e.g. "70.9%").
        """
        return compute_remaining_portion(number_issued, number_remaining)

    # --------- Decoy tools (exposed but not needed for the answer) ---------
    @_make_tool  # type: ignore
    def get_number_cancelled_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
        """Return number of cancelled grants (decoy metric).

        Args:
            plan_id: Target plan identifier.
            fiscal_year: Fiscal year of interest.

        Returns:
            Count of cancelled securities, or ``None`` if not recorded.
        """
        return get_number_cancelled(plan_id, fiscal_year)

    @_make_tool  # type: ignore
    def get_number_exercised_tool(plan_id: int, fiscal_year: int) -> Optional[int]:
        """Return number of exercised securities (decoy metric).

        Args:
            plan_id: Target plan identifier.
            fiscal_year: Fiscal year of interest.

        Returns:
            Count of exercised securities, or ``None`` if not recorded.
        """
        return get_number_exercised(plan_id, fiscal_year)

# ---------------------------------------------------------------------------
# DETERMINISTIC (stub) IMPLEMENTATION – used when no LLM / smolagents.
# ---------------------------------------------------------------------------
FISCAL_YEAR_OF_INTEREST = 2018

def _deterministic_answer() -> str:
    """Compute the correct answer without an LLM (pure Python)."""
    plan_ids = get_plan_ids_by_approval("security_holders")
    if not plan_ids:
        raise RuntimeError("No plan approved by security holders found.")

    for pid in plan_ids:
        issued = get_number_issued(pid, FISCAL_YEAR_OF_INTEREST)
        remaining = get_number_remaining(pid, FISCAL_YEAR_OF_INTEREST)
        if issued is None or remaining is None:
            continue
        return compute_remaining_portion(issued, remaining)

    raise RuntimeError("Required metrics missing for all candidate plans.")

# ---------------------------------------------------------------------------
# Helper – create LLM-backed ToolCallingAgent (only when smolagents is present)
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    """Instantiate a ToolCallingAgent wired to our finance-domain tools."""

    tool_objects: List[Tool] = [  # type: ignore
        get_plan_ids_by_approval_tool,
        get_plan_name_tool,
        get_number_issued_tool,
        get_number_remaining_tool,
        list_metric_codes_tool,
        compute_remaining_portion_tool,
        get_number_cancelled_tool,
        get_number_exercised_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# MAIN – CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (LLM or stub) and write results to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="stub", help="Chat-model name; use 'stub' for offline mode")
    parser.add_argument("--api_key", default=None, help="API key for the chat model (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the chat API (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt (stored for transparency even in stub mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Decide execution mode
    if USE_STUB_MODEL or args.model_name.lower() == "stub":
        answer = _deterministic_answer()
        verbose_payload: Dict[str, Any] = {
            "mode": "stub",
            "system_prompt": system_prompt,
            "computed_answer": answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)  # type: ignore
        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [
                m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages  # type: ignore
            ],
            "final_output": answer,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
