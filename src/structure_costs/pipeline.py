from typing import Any, Dict

from .metrics import compute_metrics
from .models import SimulationConfig
from .parser import parse_markdown
from .semantic_parser import parse_semantic_dom
from .simulator import TraversalSimulator


def _validate_record(record: Dict[str, Any]) -> None:
    missing = [key for key in ("record_id", "response_markdown") if key not in record]
    if missing:
        raise ValueError(f"record is missing required field(s): {', '.join(missing)}")
    if not isinstance(record["record_id"], str) or not record["record_id"].strip():
        raise ValueError("record_id must be a non-empty string")
    if not isinstance(record["response_markdown"], str):
        raise ValueError("response_markdown must be a string")
    target = record.get("target")
    if target is not None and (
        not isinstance(target, dict) or not isinstance(target.get("exact_text"), str)
    ):
        raise ValueError("target must contain string field exact_text")


def analyze_record(
    record: Dict[str, Any], config: SimulationConfig = SimulationConfig()
) -> Dict[str, Any]:
    _validate_record(record)
    semantic_dom = record.get("response_semantic_dom")
    use_capture = (
        isinstance(semantic_dom, dict)
        and semantic_dom.get("version") == "chatgpt-session-semantic-dom-v1"
    )
    document = (
        parse_semantic_dom(semantic_dom, record["response_markdown"])
        if use_capture else parse_markdown(record["response_markdown"])
    )
    events = TraversalSimulator(config).simulate(document)
    metrics, target_metrics = compute_metrics(document, events, config, record.get("target"))
    return {
        "schema_version": "0.1.0",
        "record_id": record["record_id"],
        "source": {
            "prompt": record.get("prompt"),
            "response_markdown": record["response_markdown"],
            "metadata": record.get("metadata", {}),
            "structure_source": "captured_semantic_dom" if use_capture else "markdown",
        },
        "simulator": {
            "name": "generic-structural-traversal",
            "version": "0.3.0",
            "validated_against_nvda": False,
            "config": config.to_dict(),
            "disclaimer": "Synthetic traversal estimates only; not measurements or predictions of NVDA behavior.",
        },
        "document": document.to_dict(),
        "traversal": [event.to_dict() for event in events],
        "metrics": metrics,
        "target_metrics": target_metrics,
    }
