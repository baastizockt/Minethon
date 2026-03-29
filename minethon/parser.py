"""
Minethon v0.1 — Parser (Ebene B)

Consumes the flat token stream produced by the Lexer and builds an AST
(defined in ast_nodes.py).  The parser is a simple recursive-descent
implementation — no external dependencies needed.

Grammar (v0.1, simplified EBNF):

    program       ::= { event_block }
    event_block   ::= event_head COLON NEWLINE INDENT body DEDENT
    event_head    ::= WHEN PLAYER JOINS
                    | WHEN PLAYER DIES
                    | WHEN PLAYER RIGHT CLICKS
                    | WHEN BLOCK BREAKS IDENTIFIER
    body          ::= { statement NEWLINE }
    statement     ::= say_stmt | give_stmt | spawn_stmt | setblock_stmt | if_stmt
    say_stmt      ::= SAY STRING
    give_stmt     ::= GIVE IDENTIFIER NUMBER?
    spawn_stmt    ::= SPAWN IDENTIFIER
    setblock_stmt ::= SET BLOCK IDENTIFIER
    if_stmt       ::= IF condition COLON NEWLINE INDENT body DEDENT
    condition     ::= { IDENTIFIER | STRING | NUMBER }+
"""

from __future__ import annotations
from typing import List, Optional

from .lexer import Token, TokenType, Lexer
from .ast_nodes import (
    Program, EventNode, ActionNode,
    SayAction, GiveAction, SpawnAction, SetBlockAction, IfBlock,
)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class ParseError(Exception):
    """Human-friendly error with line number."""

    def __init__(self, message: str, line: int):
        self.line = line
        super().__init__(f"[Zeile {line}] Parser-Fehler: {message}")


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

class Parser:
    """
    Recursive-descent parser for Minethon v0.1.

    Usage:
        parser = Parser(tokens)
        program = parser.parse()
    """

    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # -- navigation --------------------------------------------------------

    def _current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF, "", 0, 0)

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return Token(TokenType.EOF, "", 0, 0)

    def _advance(self) -> Token:
        tok = self._current()
        self.pos += 1
        return tok

    def _expect(self, ttype: TokenType, hint: str = "") -> Token:
        tok = self._current()
        if tok.type != ttype:
            expected = hint or ttype.name
            raise ParseError(
                f"Erwartet: {expected}, erhalten: '{tok.value}' ({tok.type.name}).",
                tok.line,
            )
        return self._advance()

    def _skip_newlines(self) -> None:
        while self._current().type == TokenType.NEWLINE:
            self._advance()

    # -- grammar rules -----------------------------------------------------

    def parse(self) -> Program:
        """Entry point — parse the full token list into a Program AST."""
        program = Program(line=1)
        self._skip_newlines()

        while self._current().type not in (TokenType.EOF,):
            event = self._parse_event()
            program.events.append(event)
            self._skip_newlines()

        return program

    def _parse_event(self) -> EventNode:
        """Parse a single event block (when ... : INDENT body DEDENT)."""
        when_tok = self._expect(TokenType.WHEN, "'when'")
        event_type, parameter = self._parse_event_head()

        self._expect(TokenType.COLON, "':'")
        self._expect(TokenType.NEWLINE, "Zeilenumbruch nach ':'")
        self._expect(TokenType.INDENT, "Einrückung")

        body = self._parse_body()

        self._expect(TokenType.DEDENT, "Einrückungsende")

        return EventNode(
            line=when_tok.line,
            event_type=event_type,
            parameter=parameter,
            body=body,
        )

    def _parse_event_head(self) -> tuple[str, Optional[str]]:
        """
        Determine which event we're looking at and return
        (canonical_name, optional_parameter).
        """
        tok = self._current()

        # ── player events ─────────────────────────────────────────────
        if tok.type == TokenType.PLAYER:
            self._advance()
            next_tok = self._current()

            if next_tok.type == TokenType.JOINS:
                self._advance()
                return ("player_joins", None)

            if next_tok.type == TokenType.DIES:
                self._advance()
                return ("player_dies", None)

            if next_tok.type == TokenType.RIGHT:
                self._advance()
                self._expect(TokenType.CLICKS, "'clicks'")
                return ("player_right_clicks", None)

            raise ParseError(
                f"Unbekanntes Spieler-Event: 'when player {next_tok.value} ...'",
                next_tok.line,
            )

        # ── block events ──────────────────────────────────────────────
        if tok.type == TokenType.BLOCK:
            self._advance()
            self._expect(TokenType.BREAKS, "'breaks'")
            block_tok = self._expect(TokenType.IDENTIFIER, "Block-Name")
            return ("block_breaks", block_tok.value)

        raise ParseError(
            f"Unbekannter Event-Typ nach 'when': '{tok.value}'.",
            tok.line,
        )

    def _parse_body(self) -> List[ActionNode]:
        """Parse the indented body of an event or if-block."""
        actions: List[ActionNode] = []

        while self._current().type not in (TokenType.DEDENT, TokenType.EOF):
            self._skip_newlines()
            if self._current().type in (TokenType.DEDENT, TokenType.EOF):
                break
            action = self._parse_statement()
            actions.append(action)
            # Consume trailing newline(s) after the statement
            self._skip_newlines()

        return actions

    def _parse_statement(self) -> ActionNode:
        """Dispatch to the correct statement parser."""
        tok = self._current()

        if tok.type == TokenType.SAY:
            return self._parse_say()
        if tok.type == TokenType.GIVE:
            return self._parse_give()
        if tok.type == TokenType.SPAWN:
            return self._parse_spawn()
        if tok.type == TokenType.SET:
            return self._parse_set_block()
        if tok.type == TokenType.IF:
            return self._parse_if()

        raise ParseError(
            f"Unbekannte Anweisung: '{tok.value}'. "
            f"Erlaubt sind: say, give, spawn, set block, if.",
            tok.line,
        )

    # -- individual statement parsers --------------------------------------

    def _parse_say(self) -> SayAction:
        tok = self._advance()  # consume SAY
        string_tok = self._expect(TokenType.STRING, "Text in Anführungszeichen")
        # Strip surrounding quotes
        text = string_tok.value[1:-1]
        return SayAction(line=tok.line, text=text)

    def _parse_give(self) -> GiveAction:
        tok = self._advance()  # consume GIVE
        item_tok = self._expect(TokenType.IDENTIFIER, "Item-Name")
        count = 1
        if self._current().type == TokenType.NUMBER:
            count = int(self._advance().value)
        return GiveAction(line=tok.line, item=item_tok.value, count=count)

    def _parse_spawn(self) -> SpawnAction:
        tok = self._advance()  # consume SPAWN
        entity_tok = self._expect(TokenType.IDENTIFIER, "Entity-Name")
        return SpawnAction(line=tok.line, entity=entity_tok.value)

    def _parse_set_block(self) -> SetBlockAction:
        tok = self._advance()  # consume SET
        self._expect(TokenType.BLOCK, "'block'")
        block_tok = self._expect(TokenType.IDENTIFIER, "Block-Name")
        return SetBlockAction(line=tok.line, block=block_tok.value)

    def _parse_if(self) -> IfBlock:
        tok = self._advance()  # consume IF

        # Collect everything until `:` as the condition string
        cond_parts: List[str] = []
        while self._current().type not in (TokenType.COLON, TokenType.NEWLINE, TokenType.EOF):
            cond_parts.append(self._advance().value)
        condition = " ".join(cond_parts)

        self._expect(TokenType.COLON, "':'")
        self._expect(TokenType.NEWLINE, "Zeilenumbruch nach ':'")
        self._expect(TokenType.INDENT, "Einrückung")

        body = self._parse_body()

        self._expect(TokenType.DEDENT, "Einrückungsende")

        return IfBlock(line=tok.line, condition=condition, body=body)


# ---------------------------------------------------------------------------
# Convenience: source text → AST in one call
# ---------------------------------------------------------------------------

def parse_source(source: str) -> Program:
    """Lex + parse a raw Minethon source string into a Program AST."""
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()
