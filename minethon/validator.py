"""
Minethon v0.1 — Semantic Validator / Pre-Check (Ebene C)

Walks the AST *before* any Java code is generated and checks:
  • Every item in a GiveAction exists in the Registry
  • Every entity in a SpawnAction exists in the Registry
  • Every block in a SetBlockAction or block_breaks event exists in the Registry
  • IfBlock bodies are validated recursively

On the first error the process aborts with a clear, German error message
pointing to the exact line in the .minethon source.
"""

from __future__ import annotations
from typing import List

from .ast_nodes import (
    Program, EventNode, ActionNode,
    SayAction, GiveAction, SpawnAction, SetBlockAction, IfBlock,
)
from .registry import Registry


# ---------------------------------------------------------------------------
# Error type
# ---------------------------------------------------------------------------

class ValidationError(Exception):
    """Human-friendly validation error with line number."""

    def __init__(self, message: str, line: int):
        self.line = line
        super().__init__(f"[Zeile {line}] Validierungs-Fehler: {message}")


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

class Validator:
    """
    Semantic pre-check for a Minethon AST.

    Usage:
        validator = Validator(registry)
        validator.validate(program)          # raises ValidationError on failure
    """

    def __init__(self, registry: Registry | None = None) -> None:
        self.registry = registry or Registry()

    # -- public API --------------------------------------------------------

    def validate(self, program: Program) -> None:
        """Validate the full program.  Raises ValidationError on first problem."""
        for event in program.events:
            self._validate_event(event)

    # -- event-level -------------------------------------------------------

    def _validate_event(self, event: EventNode) -> None:
        # If the event carries a block parameter (block_breaks <block>),
        # verify that block is known.
        if event.event_type == "block_breaks" and event.parameter:
            self._require_block(event.parameter, event.line)

        for action in event.body:
            self._validate_action(action)

    # -- action-level ------------------------------------------------------

    def _validate_action(self, action: ActionNode) -> None:
        if isinstance(action, GiveAction):
            self._require_item(action.item, action.line)
            if action.count < 1:
                raise ValidationError(
                    f"Die Anzahl bei 'give' muss mindestens 1 sein (erhalten: {action.count}).",
                    action.line,
                )
            if action.count > 64:
                raise ValidationError(
                    f"Die Anzahl bei 'give' darf maximal 64 sein (erhalten: {action.count}).",
                    action.line,
                )

        elif isinstance(action, SpawnAction):
            self._require_entity(action.entity, action.line)

        elif isinstance(action, SetBlockAction):
            self._require_block(action.block, action.line)

        elif isinstance(action, IfBlock):
            if not action.condition.strip():
                raise ValidationError(
                    "Ein 'if'-Block braucht eine Bedingung.",
                    action.line,
                )
            # Recursively validate the if-body
            for child in action.body:
                self._validate_action(child)

        elif isinstance(action, SayAction):
            if not action.text:
                raise ValidationError(
                    "'say' braucht einen Text in Anführungszeichen.",
                    action.line,
                )

    # -- registry lookups with friendly errors -----------------------------

    def _require_item(self, name: str, line: int) -> None:
        if self.registry.lookup_item(name) is None:
            known = ", ".join(self.registry.all_item_names())
            raise ValidationError(
                f"Das Item '{name}' ist Minethon nicht bekannt.\n"
                f"         Bekannte Items: {known}",
                line,
            )

    def _require_block(self, name: str, line: int) -> None:
        if self.registry.lookup_block(name) is None:
            known = ", ".join(self.registry.all_block_names())
            raise ValidationError(
                f"Der Block '{name}' ist Minethon nicht bekannt.\n"
                f"         Bekannte Blöcke: {known}",
                line,
            )

    def _require_entity(self, name: str, line: int) -> None:
        if self.registry.lookup_entity(name) is None:
            known = ", ".join(self.registry.all_entity_names())
            raise ValidationError(
                f"Die Entity '{name}' ist Minethon nicht bekannt.\n"
                f"         Bekannte Entities: {known}",
                line,
            )
