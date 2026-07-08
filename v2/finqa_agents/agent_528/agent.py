import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (the evaluation image is expected to have this package)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – handled in evaluation infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names,
    get_company_id_by_name,
    list_aro_balance_labels_for_company,
    get_aro_balance_for_company_by_label,
    list_snapshot_dates_for_company,
    get_snapshot_component_amount,
)

###############################################################################
# Tool wrappers – exposed to the LLM through *smolagents*                     #
###############################################################################


@_tool
def list_all_company_names_tool() -> List[str]:
    """Return all company names stored in the synthetic finance database.

    Returns
    -------
    List[str]
        Alphabetically-sorted list of company names.
    """
    return list_all_company_names()


@_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Resolve the numeric *company_id* for a company.

    Args:
        company_name: Exact (case-insensitive) name of the company as it appears
            in the database.

    Returns:
        The integer ``company_id`` if the company exists, otherwise ``None``.
    """
    return get_company_id_by_name(company_name)


@_tool
def list_aro_balance_labels_for_company_tool(company_id: int) -> List[str]:
    """List every ARO balance *label* belonging to a specific company.

    Args:
        company_id: Numeric identifier of the company (see
            ``get_company_id_by_name_tool``).

    Returns:
        Chronologically-ordered list of free-text labels describing each ARO
        snapshot for the company.
    """
    return list_aro_balance_labels_for_company(company_id)


@_tool
def get_aro_balance_for_company_by_label_tool(company_id: int, label: str) -> Optional[int]:
    """Fetch the ARO balance (in millions) matching *label* for *company_id*.

    Args:
        company_id: Numeric identifier of the company.
        label: Exact balance label obtained from
            ``list_aro_balance_labels_for_company_tool``.

    Returns:
        The balance in millions if present, otherwise ``None``.
    """
    return get_aro_balance_for_company_by_label(company_id, label)


@_tool
def list_snapshot_dates_for_company_tool(company_id: int, start_date: str, end_date: str) -> List[str]:
    """Return raw snapshot *dates* for a company between two endpoints.

    Args:
        company_id: Numeric identifier of the company.
        start_date: Inclusive lower-bound date in ISO format (YYYY-MM-DD).
        end_date: Inclusive upper-bound date in ISO format (YYYY-MM-DD).

    Returns:
        List of snapshot dates (YYYY-MM-DD) sorted chronologically.
    """
    return list_snapshot_dates_for_company(company_id, start_date, end_date)


@_tool
def get_snapshot_component_amount_tool(snapshot_id: int, component_type: str) -> Optional[int]:
    """Retrieve a sub-component amount for a specific ARO snapshot.

    Args:
        snapshot_id: Primary-key of the snapshot in question.
        component_type: Which component is desired – one of ``opening``,
            ``additions``, ``accretion``, ``payments`` or ``closing`` (case-insensitive).

    Returns:
        The amount (in millions) for the requested component if it exists, else
        ``None``.
    """
    return get_snapshot_component_amount(snapshot_id, component_type)


###############################################################################
# Helper – build a ToolCallingAgent wired to the above tool wrappers          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure the smolagents *ToolCallingAgent*.

    Args:
        model_name: Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key: Provider API key (if required by the execution environment).
        api_base: Alternative base URL for OpenAI-compatible endpoints.

    Returns:
        A ready-to-run ``ToolCallingAgent`` bound to our domain tools.
    """

    tools = [
        list_all_company_names_tool,
        get_company_id_by_name_tool,
        list_aro_balance_labels_for_company_tool,
        get_aro_balance_for_company_by_label_tool,
        list_snapshot_dates_for_company_tool,
        get_snapshot_component_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,       # keep evaluation runtime bounded
        verbosity_level=0,  # set >0 for debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent once, persisting the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL for OpenAI-compatible endpoints")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Normalise output & verbose payload
    if isinstance(result, str):
        final_answer = result.strip()
        verbose_payload = {"answer": final_answer, "messages": []}
    else:
        final_answer = str(getattr(result, "output", "")).strip()
        # Messages may include non-serialisable objects; cast to string.
        verbose_payload = {
            "answer": final_answer,
            "messages": str(getattr(result, "messages", "")),
        }

    # 4️⃣  Persist artefacts expected by the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()