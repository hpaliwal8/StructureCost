from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SourceSpan:
    start_line: int
    end_line: int


@dataclass
class InlineElement:
    kind: str
    text: str
    start: int
    end: int
    destination: Optional[str] = None


@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str
    message: str
    line_start: Optional[int] = None
    line_end: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Node:
    id: str
    kind: str
    text: str = ""
    depth: int = 0
    source: Optional[SourceSpan] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    inline_elements: List[InlineElement] = field(default_factory=list)
    children: List["Node"] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SimulationConfig:
    words_per_minute: float = 180.0
    pause_after_event_ms: int = 250
    announce_headings: bool = True
    announce_lists: bool = True
    announce_list_items: bool = True
    announce_tables: bool = True
    announce_table_coordinates: bool = True
    announce_code_blocks: bool = True
    announce_block_quotes: bool = True
    announce_controls: bool = True
    announce_thematic_breaks: bool = True
    announce_links: bool = True
    announce_bold_labels: bool = False

    def __post_init__(self) -> None:
        if self.words_per_minute <= 0:
            raise ValueError("words_per_minute must be greater than zero")
        if self.pause_after_event_ms < 0:
            raise ValueError("pause_after_event_ms cannot be negative")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SpeechEvent:
    index: int
    node_id: str
    node_kind: str
    event_kind: str
    spoken_text: str
    source_text: str
    is_structural_announcement: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
