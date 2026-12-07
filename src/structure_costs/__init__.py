"""Structure Costs MVP.

The package models Markdown structure and a configurable, generic spoken
traversal. It does not model or claim parity with NVDA.
"""

from .comparison import analyze_pair
from .corpus import integrate_corpus
from .pipeline import analyze_record

__all__ = ["analyze_pair", "analyze_record", "integrate_corpus"]
__version__ = "0.1.0"
