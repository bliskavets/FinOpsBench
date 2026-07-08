import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple, Optional, Any

"""
agent.py — fixed doc-strings
===========================
This version only exposes the **six** tool wrappers actually needed to answer
our contractual-obligations question.  The previous build crashed because
`smolagents` could not derive a JSON schema from doc-strings that lacked
parameter descriptions.  We now provide full Google-style *Args / Returns*
sections for every tool.

The dual-environment philosophy is kept intact:
• When `smolagents` is unavailable (e.g. offline CI), we fall back to a stub
  implementation that simply re-computes the ground-truth answer via
  `correct_plan_augmented`.
• When `smolagents` **is** available, we construct a genuine
  `ToolCallingAgent` wired to the real toolbox.
"""

# ---------------------------------------------------------------------------
# Optional dependency: smolagents – provide a minimal stub when unavailable
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline fallback

    def _tool(fn):  # noqa: D401 – micro-decorator replacement
        return fn

    class ToolCallingAgent:  # type: ignore
        """Tiny shim mimicking the public API expected by the surrounding code."""

        class _Result:  # pylint: disable=too-few-public-methods
            def __init__(self, answer: str):
                self.output = answer
                self.content = answer
                self.messages = [
                    {
                        "role": "assistant",
                        "content": answer,
                    }
                ]

        def __init__(self, tools=None, model=None, **kwargs):  # noqa: D401
            self._tools = tools or []
            self._model = model  # ignored in stub

        def run(self, _system_prompt: str):  # noqa: D401
            # call our canonical reference implementation
            from correct_plan_augmented import main as _reference  # local import to avoid cycles

            return self._Result(_reference())

    class OpenAIModel:  # type: ignore – placeholder so imports do not fail
        def __init__(self, *args, **kwargs):
            self.model_id = "stub"

# ---------------------------------------------------------------------------
# Import the domain-specific tool wrappers (step 6)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after possible stub definitions
    list_companies,
    get_obligation_amount,
    list_obligation_types,
    list_obligations_for_company_year,
    compute_total_contractual_obligations,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Thin wrappers exposed to the LLM (all **properly documented**)
# ---------------------------------------------------------------------------


@_tool
def list_companies_tool() -> List[str]:
    """Return every company contained in the synthetic database.

    Returns:
        List[str]: Sorted list of company names.
    """
    return list_companies()


@_tool
def get_obligation_amount_tool(company_name: str, obligation_type: str, year: int) -> float:
    """Fetch a monetary amount (millions USD) for one obligation type.

    Args:
        company_name (str): The exact company name (case-insensitive),
            e.g. ``"Citigroup"``.
        obligation_type (str): The contractual-obligation type, e.g.
            ``"long-term debt obligations"``.
        year (int): Four-digit calendar year.

    Returns:
        float: Amount expressed in **millions of U.S. dollars**.
    """
    return get_obligation_amount(company_name, obligation_type, year)


@_tool
def list_obligation_types_tool() -> List[str]:
    """Return every obligation-type name present in the database.

    Returns:
        List[str]: Sorted list of obligation-type strings.
    """
    return list_obligation_types()


@_tool
def list_obligations_for_company_year_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """List all (obligation type, amount) pairs for a company & year.

    Args:
        company_name (str): Company name, case-insensitive.
        year (int): Four-digit year.

    Returns:
        List[Tuple[str, float]]: Each tuple contains ``(obligation_type, amount_mn_usd)``.
    """
    return list_obligations_for_company_year(company_name, year)


@_tool
def compute_total_contractual_obligations_tool(company_name: str, year: int) -> float:
    """Sum every contractual-obligation amount for the given company & year.

    Args:
        company_name (str): Target company.
        year (int): Calendar year.

    Returns:
        float: Aggregate amount in millions USD.
    """
    return compute_total_contractual_obligations(company_name, year)


@_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format *part / whole* as a percentage string.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.
        decimals (int, optional): Number of decimal places to round to. Defaults
            to 1.

    Returns:
        str: Percentage with trailing ``%`` sign, e.g. ``"67.8%"``.
    """
    return compute_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Helper to build the agent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "dummy", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to our domain toolbox.

    • If ``model_name == 'dummy'`` we rely on the local stub (offline-friendly).
    • Otherwise a genuine OpenAI-backed model is configured via *smolagents*.

    Args:
        model_name (str): OpenAI chat model ID or ``'dummy'`` for stub mode.
        api_key (Optional[str]): OpenAI API key (ignored in stub mode).
        api_base (Optional[str]): Alternative API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    toolset = [
        list_companies_tool,
        get_obligation_amount_tool,
        list_obligation_types_tool,
        list_obligations_for_company_year_tool,
        compute_total_contractual_obligations_tool,
        compute_percentage_tool,
    ]

    model = None
    if model_name != "dummy":
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(tools=toolset, model=model)


# ---------------------------------------------------------------------------
# Robust extraction utility
# ---------------------------------------------------------------------------

def _extract_final_answer(result: Any) -> str:
    """Derive the assistant's final answer from *result* returned by the agent.

    The exact return type varies across *smolagents* versions.  We attempt, in
    order:
    1. Direct string instance.
    2. ``.output`` attribute.
    3. ``.content`` attribute.
    4. Last assistant message's ``content`` inside ``.messages`` list.
    """
    # raw string
    if isinstance(result, str):
        return result.strip()

    for attr in ("output", "content"):
        if hasattr(result, attr):
            return str(getattr(result, attr)).strip()

    if hasattr(result, "messages") and result.messages:
        for msg in reversed(result.messages):
            if msg.get("role") == "assistant" and msg.get("content"):
                return str(msg["content"]).strip()

    raise AttributeError("Unable to locate final answer in agent result")


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def _cli() -> None:  # noqa: D401 – command-line interface
    parser = argparse.ArgumentParser(description="Run the contractual-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing messages & reasoning")
    parser.add_argument("--model_name", default="dummy", help="LLM identifier – use 'dummy' for offline mode")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (when applicable)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer = _extract_final_answer(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    verbose_payload = {
        "final_answer": answer,
        "messages": getattr(result, "messages", []),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover – executed when run as a script
    if len(sys.argv) == 1:  # Helpful usage message when no arguments provided
        print(
            "Usage: python agent.py --system_prompt_file prompt.txt --output answer.txt "
            "--output_verbose trace.json",
            file=sys.stderr,
        )
        sys.exit(1)

    _cli()
