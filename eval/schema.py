from dataclasses import dataclass, field
from typing import Literal, Optional
from collections.abc import Callable

# Each case has exactly one dimension, the asepct of agent behavior it is designed to stress
Dimension = Literal["clean_data", "edge_data", "ambiguous_routing", "chaining", "negative"]

# Test suite where the eval case belongs
Suite = Literal["single", "multi", "negative"]

# TODO: design a verification pattern for multi reasoning
@dataclass
class GroundingCheck:
    """Assert step N+1's param value comes from step N's output."""
    from_step: int          # step index whose output contains the source value
    to_step: int            # step index whose tool input should use it
    field: str              # field name to trace, e.g. "login"

@dataclass
class Case:
    id: str
    owner: str 
    repo: str
    question: str
    suite: Suite
    dimension: Dimension
    
    expected_keywords: list[str] = field(default_factory=list)   # expected keywords in agent's final answer
    expected_tools:    list[str] = field(default_factory=list)   # tools that should be called (empty for negatives)
    
    # unit_test: Optional[unittest.TestCase] = None                # only for checking ground truth (single)
    unit_test: Optional[Callable[[dict], bool]] = None           # only for checking ground truth (single)
    grounding: Optional[GroundingCheck] = None                   # only for chaining cases (multi)
    
    # TBD
    # LLM judge will also need a system prompt, but depending on what the question actually is,
    # we may need to include extra notes or even tools 
    notes: str = ""                                 # TODO: rubric hint for LLM judge 
