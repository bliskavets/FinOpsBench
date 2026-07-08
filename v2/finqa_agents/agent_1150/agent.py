import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Optional dependency – allow the file to import even when *smolagents* is
# not present in the python env used by the autograder.  In that case the
# module will raise at runtime (and the caller can inspect the message).
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError:  # pragma: no cover – keep import-safe
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    def _tool(fn):  # type: ignore
        """Shim decorator used when *smolagents* is absent."""
        return fn

# ---------------------------------------------------------------------------
# Wire database path *before* loading the high-level helpers so every tool
# points to the correct SQLite file no matter the CWD.
# ---------------------------------------------------------------------------
import tools_augmented as _ta  # noqa: E402 – late import intentional
_ta.DB_PATH = str(Path(__file__).with_name("synthetic_finance.db").resolve())

# ---------------------------------------------------------------------------
#                               TOOL WRAPPERS
# ---------------------------------------------------------------------------
# Every wrapper requires a proper **return type annotation** so that
# *smolagents* can autogenerate each JSON schema.  Missing annotations were
# the cause of the crash in the previous iteration of the file.
# ---------------------------------------------------------------------------


@_tool
def list_all_acquisition_codes() -> List[str]:
    """Return every acquisition code stored in the database.

    Returns:
        List[str]: e.g. ["FIS_GAMING", "XYZ_PAY", ...].
    """
    return _ta.list_all_acquisition_codes()


@_tool
def describe_acquisition(acquisition_code: str) -> Dict[str, str]:  # type: ignore[override]
    """Retrieve a concise fact-sheet for a given acquisition.

    Args:
        acquisition_code (str): Public code identifying the acquisition.

    Returns:
        Dict[str, str]: Keys are ``acquisition_id``, ``description`` and
        ``acquisition_date``.
    """
    return _ta.describe_acquisition(acquisition_code)


@_tool
def list_components(acquisition_code: str) -> List[Dict[str, float]]:  # type: ignore[override]
    """List all accounting components for the selected acquisition.

    Args:
        acquisition_code (str): The acquisition code, e.g. ``"FIS_GAMING"``.

    Returns:
        List[Dict[str, float]]: Each dict has ``component_name`` and ``amount``.
    """
    return _ta.list_components(acquisition_code)


@_tool
def get_component_amount(acquisition_code: str, component_name: str) -> float:  # type: ignore[override]
    """Fetch the monetary amount of a specific component.

    Args:
        acquisition_code (str): Identifier of the acquisition.
        component_name  (str): Exact component name, e.g. ``"goodwill"``.

    Returns:
        float: Amount in *thousands* of US dollars.
    """
    return _ta.get_component_amount(acquisition_code, component_name)


@_tool
def get_amount_of_goodwill(acquisition_code: str) -> float:
    """Return the goodwill amount for the requested acquisition.

    Args:
        acquisition_code (str): Identifier of the acquisition.

    Returns:
        float: Goodwill amount (thousands USD).
    """
    return _ta.get_amount_of_goodwill(acquisition_code)


@_tool
def get_total_purchase_consideration(acquisition_code: str) -> float:
    """Return *total purchase consideration* for the requested acquisition.

    Args:
        acquisition_code (str): Identifier of the acquisition.

    Returns:
        float: Total purchase consideration (thousands USD).
    """
    return _ta.get_total_purchase_consideration(acquisition_code)


@_tool
def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: E501
    """Convert a ratio to a formatted percentage string.

    Args:
        numerator   (float): Numerator of the fraction.
        denominator (float): Denominator (non-zero).
        decimals    (int, optional): Decimal places. Default is ``1``.

    Returns:
        str: Percentage like ``"39.7%"``.
    """
    return _ta.calculate_percentage(numerator, denominator, decimals)


# ––– Optional / potentially misleading helpers –––
@_tool
def get_component_category(component_name: str) -> str:
    """Return the category label for a component (intangible, liability, ...).

    Args:
        component_name (str): Component name (case-insensitive).

    Returns:
        str: Category label associated with the component.
    """
    return _ta.get_component_category(component_name)


@_tool
def list_components_by_category(acquisition_code: str, category_label: str) -> List[str]:  # type: ignore[override]
    """List component names that belong to a given category.

    Args:
        acquisition_code (str): Identifier of the acquisition.
        category_label  (str): Category filter, e.g. ``"intangible"``.

    Returns:
        List[str]: Component names satisfying the criteria.
    """
    return _ta.list_components_by_category(acquisition_code, category_label)

# ---------------------------------------------------------------------------
# Helper – produce the ground-truth answer via tool calls (used by tests).
# ---------------------------------------------------------------------------

def _compute_correct_answer() -> str:
    target = next(code for code in list_all_acquisition_codes() if "FIS" in code.upper())
    gw_amt = get_amount_of_goodwill(target)
    total_amt = get_total_purchase_consideration(target)
    return calculate_percentage(gw_amt, total_amt, decimals=1)

# ---------------------------------------------------------------------------
# Build the `ToolCallingAgent` instance
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a *smolagents* ToolCallingAgent wired to our wrappers."""
    if ToolCallingAgent is None:  # pragma: no cover
        raise RuntimeError("'smolagents' not installed – unable to launch agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore

    tool_objs = [
        list_all_acquisition_codes,
        describe_acquisition,
        list_components,
        get_component_amount,
        get_amount_of_goodwill,
        get_total_purchase_consideration,
        calculate_percentage,
        get_component_category,
        list_components_by_category,
    ]

    return ToolCallingAgent(tools=tool_objs, model=model, max_steps=10, return_full_result=True)  # type: ignore

# ---------------------------------------------------------------------------
# CLI entry-point – used by the evaluation harness.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (tool-calling LLM).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())
    Path(args.output_verbose).write_text(json.dumps({"messages": agent_result.messages}, default=str))


if __name__ == "__main__":  # pragma: no cover
    try:
        main()
    except Exception as exc:
        print(f"[agent.py] Error: {exc}", file=sys.stderr)
        sys.exit(1)