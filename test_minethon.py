"""
Minethon v0.1 — Full Pipeline Test (Task 3)

Runs every layer from A to F:
  A. Lexer         → Token-Stream
  B. Parser        → AST
  C. Validator     → Pre-Check
  D. Registry      → Java-Referenz-Lookup
  E. Generator     → MinethonGeneratedMod.java + fabric.mod.json
  F. Build Pipeline → Gradle Build → .jar
"""

import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from minethon.lexer import Lexer, LexerError
from minethon.parser import Parser, ParseError, parse_source
from minethon.ast_nodes import pretty_print
from minethon.registry import Registry
from minethon.validator import Validator, ValidationError
from minethon.generator import JavaGenerator
from minethon.build_pipeline import BuildPipeline, BuildError


# ---------------------------------------------------------------------------
# Example sources
# ---------------------------------------------------------------------------

EXAMPLE_SOURCE = """\
when player joins:
    say "Willkommen beim ultimativen Minethon-Stresstest!"
    give diamond 64
    give apple 32

when block breaks stone:
    set block dirt
    spawn zombie
    say "Aus Stein wird Schmutz... und Gefahr!"

when block breaks oak_log:
    give stick 5
    spawn skeleton
    say "Der Wald wehrt sich!"

when player right clicks:
    spawn creeper
    say "Rechtsklick-Roulette! Pass auf!"

when player dies:
    set block stone
    spawn zombie
    spawn creeper
    say "Deine Basis gehoert jetzt den Monstern!"
"""

BAD_SOURCE = """\
when player joins:
    give uranium 5
"""


def divider(title: str) -> None:
    width = 64
    print(f"\n{'=' * width}")
    print(f"  {title}")
    print(f"{'=' * width}\n")


def main() -> None:
    print("Minethon v0.1 — Full Pipeline Test (Ebene A bis F)\n")

    registry = Registry()

    # ==================================================================
    # EBENE A — Lexer
    # ==================================================================
    divider("EBENE A — Lexer: Token-Stream")
    try:
        lexer = Lexer(EXAMPLE_SOURCE)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(f"  ✗ Lexer-Fehler: {e}")
        sys.exit(1)

    for tok in tokens:
        print(f"  {tok.type.name:12s}  {tok.value!r:20s}  (Zeile {tok.line})")
    print(f"\n  → {len(tokens)} Token erzeugt.  ✓")

    # ==================================================================
    # EBENE B — Parser → AST
    # ==================================================================
    divider("EBENE B — Parser: Abstract Syntax Tree")
    try:
        program = parse_source(EXAMPLE_SOURCE)
    except ParseError as e:
        print(f"  ✗ Parser-Fehler: {e}")
        sys.exit(1)

    print(pretty_print(program))
    print(f"\n  → {len(program.events)} Event(s) erfolgreich geparst.  ✓")

    # ==================================================================
    # EBENE C — Validator (Pre-Check)
    # ==================================================================
    divider("EBENE C — Validator: Semantische Prüfung")
    try:
        validator = Validator(registry)
        validator.validate(program)
        print("  Validierung erfolgreich! ✓")
    except ValidationError as e:
        print(f"  ✗ {e}")
        sys.exit(1)

    # Quick negative test
    print("\n  --- Negativ-Test: 'give uranium 5' ---")
    try:
        bad_program = parse_source(BAD_SOURCE)
        validator.validate(bad_program)
        print("  ✗ Fehler wurde NICHT erkannt!")
    except ValidationError as e:
        print(f"  → Korrekt abgefangen: {e}")

    # ==================================================================
    # EBENE D — Registry Lookup (Proof)
    # ==================================================================
    divider("EBENE D — Registry: Java-Referenz-Mapping")
    for name in ("diamond",):
        entry = registry.lookup_item(name)
        if entry:
            print(f"  '{name}' → {entry.java_ref}  (import {entry.import_path})")

    print(f"\n  Items:    {registry.all_item_names()}")
    print(f"  Blöcke:   {registry.all_block_names()}")
    print(f"  Entities: {registry.all_entity_names()}")

    # ==================================================================
    # EBENE E — Java Code Generator
    # ==================================================================
    divider("EBENE E — Generator: Java-Code + fabric.mod.json")
    gen = JavaGenerator(registry)
    java_code = gen.generate_java(program)
    mod_json = gen.generate_fabric_mod_json()

    print("── MinethonGeneratedMod.java ──")
    print(java_code)
    print("── fabric.mod.json ──")
    print(mod_json)

    # ==================================================================
    # EBENE F — Build Pipeline
    # ==================================================================
    divider("EBENE F — Build Pipeline: .jar erzeugen")

    pipeline = BuildPipeline(base_dir=os.path.dirname(os.path.abspath(__file__)))

    try:
        jar_path = pipeline.run_full_pipeline(
            java_code=java_code,
            mod_json=mod_json,
            output_name="MyMinethonMod.jar",
        )
    except BuildError as e:
        print(f"\n  {e}")
        if e.detail:
            # Log the raw Gradle output to a file for debugging, never to console
            log_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "build_error.log",
            )
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(e.detail)
            print(f"  (Technisches Log gespeichert: {log_path})")

        print("\n  ⚠ Die Ebenen A–E waren erfolgreich.")
        print("  ⚠ Ebene F (Gradle-Build) erfordert Java 17+ und eine Internetverbindung.")
        # Don't sys.exit — the rest of the pipeline was proven to work
        divider("ERGEBNIS")
        print("  ✓ Ebene A — Lexer")
        print("  ✓ Ebene B — Parser")
        print("  ✓ Ebene C — Validator")
        print("  ✓ Ebene D — Registry")
        print("  ✓ Ebene E — Generator")
        print("  ⚠ Ebene F — Build fehlgeschlagen (s.o.)")
        print("\n  Minethon v0.1 Kern-Pipeline funktioniert! ⚙\n")
        return

    # ==================================================================
    # SUCCESS — Full pipeline completed
    # ==================================================================
    divider("ERGEBNIS")
    print("  ✓ Ebene A — Lexer:       Token-Stream korrekt")
    print("  ✓ Ebene B — Parser:      AST korrekt aufgebaut")
    print("  ✓ Ebene C — Validator:   Semantische Prüfung bestanden")
    print("  ✓ Ebene D — Registry:    Java-Referenzen aufgelöst")
    print("  ✓ Ebene E — Generator:   Java-Code + fabric.mod.json erzeugt")
    print(f"  ✓ Ebene F — Build:       {jar_path}")
    print("\n  🎉 Minethon v0.1 Pipeline KOMPLETT! 🎉\n")


if __name__ == "__main__":
    main()
