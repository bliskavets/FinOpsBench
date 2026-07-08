import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency (pre-installed by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
import tools_augmented as _t  # noqa: E402 – imported after smolagents

###############################################################################
# 1️⃣  Wrap the low-level helpers with @tool so that the agent can call them   #
###############################################################################


@_make_tool
def list_companies() -> List[str]:
    """Return all company names stored in the synthetic database."""

    return _t.list_companies()


@_make_tool
def get_company_description(company_name: str) -> str:
    """Return a short narrative describing the specified company.

    Args:
        company_name: The exact company name for which the description is
            requested.

    Returns:
        A brief textual description of *company_name*.
    """

    return _t.get_company_description(company_name)


@_make_tool
def list_categories(company_name: str) -> List[str]:
    """List the obligation categories recorded for *company_name*.

    Args:
        company_name: The company whose obligation categories should be
            returned.

    Returns:
        A list of category names associated with *company_name*.
    """

    return _t.list_categories(company_name)


@_make_tool
def list_periods() -> List[str]:
    """Return the fiscal-period labels in chronological order."""

    return _t.list_periods()


@_make_tool
def get_payment_amount(
    company_name: str,
    *,
    category_name: str,
    period_label: str,
) -> float:
    """Return the obligation amount (in millions) for the given triplet.

    Args:
        company_name: The company whose data are queried.
        category_name: The obligation category (e.g., "Long-Term Debt …").
        period_label: The fiscal period label (e.g., "Fiscal 2019").

    Returns:
        The numeric amount (in millions) that matches the triplet.
    """

    return _t.get_payment_amount(company_name, category_name, period_label)


@_make_tool
def get_total_payments_for_category(
    company_name: str,
    *,
    category_name: str,
) -> float:
    """Return the *total* amount across all periods for the given inputs.

    Args:
        company_name: The company whose data are queried.
        category_name: The obligation category whose total is requested.

    Returns:
        The sum (in millions) of payments across every fiscal period for the
        specified company & category.
    """

    return _t.get_total_payments_for_category(company_name, category_name)


# The list passed to ToolCallingAgent ------------------------------------------------
TOOLS = [
    list_companies,
    get_company_description,
    list_categories,
    list_periods,
    get_payment_amount,
    get_total_payments_for_category,
]

###############################################################################
# 2️⃣  Factory that builds the *ToolCallingAgent*                              #
###############################################################################

def _build_agent(
    *,
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent instance."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,       # generous yet bounded
        verbosity_level=10, # include reasoning steps in verbose payload
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401 – script entry-point
    """Run the LLM agent and persist its answer & reasoning to disk."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File where the final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Read the system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2. Build & run the agent
    # ------------------------------------------------------------------
    agent = _build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3. Extract answer & serialisable verbose payload
    # ------------------------------------------------------------------
    if isinstance(result, dict):
        final_answer: str = str(result.get("output", "")).strip()
        verbose_payload: Any = result
    else:
        # Newer smolagents may return a dataclass-like object
        final_answer = str(getattr(result, "output", "")).strip()
        verbose_payload = (
            result.to_json_serialisable()  # type: ignore[attr-defined]
            if hasattr(result, "to_json_serialisable")
            else result.__dict__
        )

    # ------------------------------------------------------------------
    # 4. Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )


if __name__ == "__main__":  # pragma: no cover
    main()