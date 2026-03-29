"""
Minethon v0.1 — Lexer (Ebene A)

Transforms raw .minethon source text into a flat list of tokens.
The lexer is indentation-aware: it emits explicit INDENT / DEDENT tokens
so the parser never has to deal with whitespace counting.
"""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, auto
from typing import List


# ---------------------------------------------------------------------------
# Token types
# ---------------------------------------------------------------------------

class TokenType(Enum):
    # Structural
    INDENT   = auto()
    DEDENT   = auto()
    NEWLINE  = auto()
    EOF      = auto()

    # Keywords / event heads
    WHEN     = auto()   # "when"
    PLAYER   = auto()   # "player"
    BLOCK    = auto()   # "block"
    JOINS    = auto()   # "joins"
    DIES     = auto()   # "dies"
    RIGHT    = auto()   # "right"
    CLICKS   = auto()   # "clicks"
    BREAKS   = auto()   # "breaks"
    COLON    = auto()   # ":"

    # Action keywords
    GIVE     = auto()
    SPAWN    = auto()
    SAY      = auto()
    SET      = auto()
    IF       = auto()

    # Literals
    IDENTIFIER = auto()  # item/block/entity names, condition fragments
    STRING     = auto()  # "..." including quotes
    NUMBER     = auto()  # integer literal

    # Catch-all
    UNKNOWN  = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    line: int   # 1-based
    col: int    # 1-based


# ---------------------------------------------------------------------------
# Keyword map
# ---------------------------------------------------------------------------

KEYWORDS = {
    "when":    TokenType.WHEN,
    "player":  TokenType.PLAYER,
    "block":   TokenType.BLOCK,
    "joins":   TokenType.JOINS,
    "dies":    TokenType.DIES,
    "right":   TokenType.RIGHT,
    "clicks":  TokenType.CLICKS,
    "breaks":  TokenType.BREAKS,
    "give":    TokenType.GIVE,
    "spawn":   TokenType.SPAWN,
    "say":     TokenType.SAY,
    "set":     TokenType.SET,
    "if":      TokenType.IF,
}


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

class LexerError(Exception):
    """Human-friendly error with line number."""

    def __init__(self, message: str, line: int):
        self.line = line
        super().__init__(f"[Zeile {line}] Lexer-Fehler: {message}")


class Lexer:
    """
    Indentation-aware tokeniser for Minethon v0.1.

    Usage:
        lexer = Lexer(source_code)
        tokens = lexer.tokenize()
    """

    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: List[Token] = []
        self.indent_stack: List[int] = [0]  # current indentation levels

    def tokenize(self) -> List[Token]:
        """Run the full lexer and return the token list."""
        raw_lines = self.source.splitlines()
        line_no = 0

        for raw_line in raw_lines:
            line_no += 1

            # Skip completely blank lines
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            # ── Indentation handling ──────────────────────────────────
            indent = self._measure_indent(raw_line)
            current = self.indent_stack[-1]

            if indent > current:
                self.indent_stack.append(indent)
                self.tokens.append(Token(TokenType.INDENT, "", line_no, 1))
            else:
                while indent < self.indent_stack[-1]:
                    self.indent_stack.pop()
                    self.tokens.append(Token(TokenType.DEDENT, "", line_no, 1))
                if indent != self.indent_stack[-1]:
                    raise LexerError(
                        "Einrückung passt zu keiner vorherigen Ebene.", line_no
                    )

            # ── Tokenize the content of the line ─────────────────────
            self._tokenize_line(stripped, line_no)
            self.tokens.append(Token(TokenType.NEWLINE, "\\n", line_no, len(stripped)))

        # Close remaining indentation levels
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, "", line_no, 1))

        self.tokens.append(Token(TokenType.EOF, "", line_no, 0))
        return self.tokens

    # -- helpers -----------------------------------------------------------

    @staticmethod
    def _measure_indent(line: str) -> int:
        """Count leading spaces (tabs are converted: 1 tab = 4 spaces)."""
        count = 0
        for ch in line:
            if ch == " ":
                count += 1
            elif ch == "\t":
                count += 4
            else:
                break
        return count

    def _tokenize_line(self, line: str, line_no: int) -> None:
        """Lex a single (already-stripped) line into tokens."""
        pos = 0
        length = len(line)

        while pos < length:
            ch = line[pos]

            # Whitespace between tokens
            if ch in (" ", "\t"):
                pos += 1
                continue

            # Colon
            if ch == ":":
                self.tokens.append(Token(TokenType.COLON, ":", line_no, pos + 1))
                pos += 1
                continue

            # String literal
            if ch == '"':
                end = line.find('"', pos + 1)
                if end == -1:
                    raise LexerError(
                        "String nicht geschlossen — fehlendes schließendes Anführungszeichen.",
                        line_no,
                    )
                value = line[pos : end + 1]       # includes quotes
                self.tokens.append(Token(TokenType.STRING, value, line_no, pos + 1))
                pos = end + 1
                continue

            # Number
            if ch.isdigit():
                start = pos
                while pos < length and line[pos].isdigit():
                    pos += 1
                value = line[start:pos]
                self.tokens.append(Token(TokenType.NUMBER, value, line_no, start + 1))
                continue

            # Identifier / keyword
            if ch.isalpha() or ch == "_":
                start = pos
                while pos < length and (line[pos].isalnum() or line[pos] == "_"):
                    pos += 1
                word = line[start:pos]
                ttype = KEYWORDS.get(word.lower(), TokenType.IDENTIFIER)
                self.tokens.append(Token(ttype, word, line_no, start + 1))
                continue

            # Unknown character
            raise LexerError(
                f"Unerwartetes Zeichen '{ch}'.", line_no
            )
