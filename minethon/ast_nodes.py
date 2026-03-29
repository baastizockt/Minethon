"""
Minethon v0.1 — AST Node Definitions (Ebene B / C)

Every construct in the Minethon DSL is represented by one of these dataclass
nodes.  The tree is intentionally flat for v0.1 — an EventNode at the root,
containing a list of ActionNodes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Union


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

@dataclass
class ASTNode:
    """Base for every AST node.  Carries source location for error messages."""
    line: int = 0       # 1-based line number in the .minethon source
    col: int = 0        # 1-based column (currently unused, reserved)


# ---------------------------------------------------------------------------
# Action nodes  (children of an event)
# ---------------------------------------------------------------------------

@dataclass
class SayAction(ASTNode):
    """say \"<text>\""""
    text: str = ""


@dataclass
class GiveAction(ASTNode):
    """give <item> <count>"""
    item: str = ""
    count: int = 1


@dataclass
class SpawnAction(ASTNode):
    """spawn <entity>"""
    entity: str = ""


@dataclass
class SetBlockAction(ASTNode):
    """set block <block>"""
    block: str = ""


@dataclass
class IfBlock(ASTNode):
    """
    if <condition>:
        <body actions>

    For v0.1 the condition is stored as a raw string; semantic validation
    is done later in the validation layer.
    """
    condition: str = ""
    body: List[ActionNode] = field(default_factory=list)


# Union of all action types the parser can produce
ActionNode = Union[SayAction, GiveAction, SpawnAction, SetBlockAction, IfBlock]

# Patch IfBlock's forward reference now that ActionNode is defined
IfBlock.__annotations__["body"] = List[ActionNode]


# ---------------------------------------------------------------------------
# Event nodes  (top-level)
# ---------------------------------------------------------------------------

@dataclass
class EventNode(ASTNode):
    """
    A top-level event handler.

    event_type — canonical string like "player_joins", "player_dies", etc.
    parameter  — optional extra token, e.g. block name in `when block breaks stone:`
    body       — ordered list of actions inside this event.
    """
    event_type: str = ""
    parameter: Optional[str] = None
    body: List[ActionNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Program root
# ---------------------------------------------------------------------------

@dataclass
class Program(ASTNode):
    """Root node — a .minethon file is a list of event handlers."""
    events: List[EventNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Pretty-printer (for debugging & the test script)
# ---------------------------------------------------------------------------

def pretty_print(node: ASTNode, indent: int = 0) -> str:
    """Return a human-readable, indented representation of the AST."""
    pad = "  " * indent
    lines: List[str] = []

    if isinstance(node, Program):
        lines.append(f"{pad}Program")
        for ev in node.events:
            lines.append(pretty_print(ev, indent + 1))

    elif isinstance(node, EventNode):
        param = f" ({node.parameter})" if node.parameter else ""
        lines.append(f"{pad}EventNode [line {node.line}]: {node.event_type}{param}")
        for action in node.body:
            lines.append(pretty_print(action, indent + 1))

    elif isinstance(node, SayAction):
        lines.append(f"{pad}SayAction [line {node.line}]: \"{node.text}\"")

    elif isinstance(node, GiveAction):
        lines.append(f"{pad}GiveAction [line {node.line}]: {node.item} x{node.count}")

    elif isinstance(node, SpawnAction):
        lines.append(f"{pad}SpawnAction [line {node.line}]: {node.entity}")

    elif isinstance(node, SetBlockAction):
        lines.append(f"{pad}SetBlockAction [line {node.line}]: {node.block}")

    elif isinstance(node, IfBlock):
        lines.append(f"{pad}IfBlock [line {node.line}]: condition=\"{node.condition}\"")
        for action in node.body:
            lines.append(pretty_print(action, indent + 1))

    return "\n".join(lines)
