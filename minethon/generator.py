"""
Minethon v0.1 — Java Code Generator (Ebene E)

Translates a validated Minethon AST into:
  1. A complete Fabric mod Java source file  (MinethonGeneratedMod.java)
  2. A minimal fabric.mod.json               (mod metadata)

The generator tracks which imports are needed based on the events and
actions actually used, so the output is always clean.
"""

from __future__ import annotations
import json
from typing import List, Set

from .ast_nodes import (
    Program, EventNode, ActionNode,
    SayAction, GiveAction, SpawnAction, SetBlockAction, IfBlock,
)
from .registry import Registry


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PACKAGE = "com.minethon.generated"
CLASS_NAME = "MinethonGeneratedMod"
MOD_ID = "minethon_mod"

# Base imports every generated mod needs
BASE_IMPORTS = {
    "net.fabricmc.api.ModInitializer",
}


# ---------------------------------------------------------------------------
# Import / code mapping per event type
# ---------------------------------------------------------------------------

EVENT_META = {
    "player_joins": {
        "imports": {
            "net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents",
            "net.minecraft.server.network.ServerPlayerEntity",
        },
        "register_open":
            "ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {\n"
            "            ServerPlayerEntity player = handler.getPlayer();",
        "register_close": "        });",
        "player_var": "player",
    },
    "player_dies": {
        "imports": {
            "net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents",
            "net.minecraft.server.network.ServerPlayerEntity",
        },
        "register_open":
            "ServerLivingEntityEvents.ALLOW_DEATH.register((entity, damageSource, damageAmount) -> {\n"
            "            if (entity instanceof ServerPlayerEntity player) {",
        "register_close":
            "            }\n"
            "            return true;\n"
            "        });",
        "player_var": "player",
    },
    "player_right_clicks": {
        "imports": {
            "net.fabricmc.fabric.api.event.player.UseBlockCallback",
            "net.minecraft.server.network.ServerPlayerEntity",
            "net.minecraft.util.ActionResult",
        },
        "register_open":
            "UseBlockCallback.EVENT.register((player, world, hand, hitResult) -> {\n"
            "            if (player instanceof ServerPlayerEntity serverPlayer) {",
        "register_close":
            "            }\n"
            "            return ActionResult.PASS;\n"
            "        });",
        "player_var": "serverPlayer",
    },
    "block_breaks": {
        "imports": {
            "net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents",
            "net.minecraft.server.network.ServerPlayerEntity",
        },
        "register_open": None,   # needs dynamic generation (block parameter)
        "register_close": None,
        "player_var": "player",
    },
}


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------

class JavaGenerator:
    """
    Converts a validated Minethon Program AST into Java source code.

    Usage:
        gen = JavaGenerator(registry)
        java_code = gen.generate_java(program)
        mod_json  = gen.generate_fabric_mod_json()
    """

    def __init__(self, registry: Registry | None = None) -> None:
        self.registry = registry or Registry()
        self._imports: Set[str] = set(BASE_IMPORTS)

    # ======================================================================
    # PUBLIC API
    # ======================================================================

    def generate_java(self, program: Program) -> str:
        """Return the complete Java source as a string."""
        self._imports = set(BASE_IMPORTS)

        # Generate event handler bodies first (this also collects imports)
        event_blocks: List[str] = []
        for event in program.events:
            event_blocks.append(self._gen_event(event))

        # Assemble final file
        lines: List[str] = []
        lines.append(f"package {PACKAGE};")
        lines.append("")

        # Sorted imports for deterministic, clean output
        for imp in sorted(self._imports):
            lines.append(f"import {imp};")
        lines.append("")

        lines.append(f"public class {CLASS_NAME} implements ModInitializer {{")
        lines.append("")
        lines.append("    @Override")
        lines.append("    public void onInitialize() {")

        for i, block in enumerate(event_blocks):
            if i > 0:
                lines.append("")  # blank line between event registrations
            lines.append(block)

        lines.append("    }")
        lines.append("}")
        lines.append("")

        return "\n".join(lines)

    def generate_fabric_mod_json(self,
                                  mod_id: str = MOD_ID,
                                  mod_name: str = "Minethon Generated Mod",
                                  description: str = "Auto-generated by Minethon v0.1",
                                  ) -> str:
        """Return a valid fabric.mod.json as a formatted string."""
        data = {
            "schemaVersion": 1,
            "id": mod_id,
            "version": "1.0.0",
            "name": mod_name,
            "description": description,
            "authors": ["Minethon"],
            "contact": {},
            "license": "MIT",
            "icon": "assets/minethon_mod/icon.png",
            "environment": "*",
            "entrypoints": {
                "main": [f"{PACKAGE}.{CLASS_NAME}"]
            },
            "mixins": [],
            "depends": {
                "fabricloader": ">=0.15.0",
                "fabric-api": "*",
                "minecraft": ">=1.20",
                "java": ">=17"
            }
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    # ======================================================================
    # EVENT GENERATION
    # ======================================================================

    def _gen_event(self, event: EventNode) -> str:
        """Generate the full event registration block."""
        meta = EVENT_META.get(event.event_type)
        if meta is None:
            return f"        // TODO: Unsupported event '{event.event_type}'"

        # Collect imports for this event
        self._imports.update(meta["imports"])

        player_var = meta["player_var"]

        # Determine indentation depth for actions
        # (deeper for events that wrap in an instanceof check)
        needs_instanceof = event.event_type in ("player_dies", "player_right_clicks")
        action_indent = "                " if needs_instanceof else "            "

        # Generate action lines
        action_lines: List[str] = []
        for action in event.body:
            action_lines.extend(
                self._gen_action(action, player_var, action_indent)
            )

        # Build the complete block
        lines: List[str] = []

        if event.event_type == "block_breaks":
            lines.extend(self._gen_block_breaks_open(event))
            action_indent_bb = "                "
            action_lines_bb: List[str] = []
            for action in event.body:
                action_lines_bb.extend(
                    self._gen_action(action, player_var, action_indent_bb)
                )
            lines.extend(action_lines_bb)
            lines.extend(self._gen_block_breaks_close())
        else:
            lines.append(f"        {meta['register_open']}")
            lines.extend(action_lines)
            lines.append(meta["register_close"])

        return "\n".join(lines)

    def _gen_block_breaks_open(self, event: EventNode) -> List[str]:
        """Generate the opening of a block_breaks handler with block filter."""
        block_entry = self.registry.lookup_block(event.parameter or "")
        block_ref = block_entry.java_ref if block_entry else "Blocks.STONE"

        if block_entry:
            self._imports.add(block_entry.import_path)

        lines = [
            "        PlayerBlockBreakEvents.BEFORE.register((world, player, pos, state, blockEntity) -> {",
            f"            if (state.isOf({block_ref})) {{",
        ]
        return lines

    def _gen_block_breaks_close(self) -> List[str]:
        return [
            "            }",
            "            return true;",
            "        });",
        ]

    # ======================================================================
    # ACTION GENERATION
    # ======================================================================

    def _gen_action(self, action: ActionNode, player_var: str,
                    indent: str) -> List[str]:
        """Generate Java statement(s) for a single action node."""

        if isinstance(action, SayAction):
            return self._gen_say(action, player_var, indent)
        if isinstance(action, GiveAction):
            return self._gen_give(action, player_var, indent)
        if isinstance(action, SpawnAction):
            return self._gen_spawn(action, player_var, indent)
        if isinstance(action, SetBlockAction):
            return self._gen_set_block(action, player_var, indent)
        if isinstance(action, IfBlock):
            return self._gen_if(action, player_var, indent)

        return [f"{indent}// TODO: Unsupported action"]

    # -- say ---------------------------------------------------------------

    def _gen_say(self, action: SayAction, player_var: str,
                 indent: str) -> List[str]:
        self._imports.add("net.minecraft.text.Text")
        # Escape Java string
        escaped = action.text.replace("\\", "\\\\").replace('"', '\\"')
        return [f'{indent}{player_var}.sendMessage(Text.literal("{escaped}"), false);']

    # -- give --------------------------------------------------------------

    def _gen_give(self, action: GiveAction, player_var: str,
                  indent: str) -> List[str]:
        entry = self.registry.lookup_item(action.item)
        if not entry:
            return [f"{indent}// ERROR: Unknown item '{action.item}'"]

        self._imports.add(entry.import_path)
        self._imports.add("net.minecraft.item.ItemStack")

        return [
            f"{indent}{player_var}.getInventory().insertStack("
            f"new ItemStack({entry.java_ref}, {action.count}));"
        ]

    # -- spawn -------------------------------------------------------------

    def _gen_spawn(self, action: SpawnAction, player_var: str,
                   indent: str) -> List[str]:
        entry = self.registry.lookup_entity(action.entity)
        if not entry:
            return [f"{indent}// ERROR: Unknown entity '{action.entity}'"]

        self._imports.add(entry.import_path)
        self._imports.add("net.minecraft.entity.SpawnReason")
        self._imports.add("net.minecraft.server.world.ServerWorld")

        return [
            f"{indent}{{",
            f"{indent}    ServerWorld serverWorld = (ServerWorld) {player_var}.getWorld();",
            f"{indent}    {entry.java_ref}.spawn(serverWorld, {player_var}.getBlockPos(), SpawnReason.COMMAND);",
            f"{indent}}}",
        ]

    # -- set block ---------------------------------------------------------

    def _gen_set_block(self, action: SetBlockAction, player_var: str,
                       indent: str) -> List[str]:
        entry = self.registry.lookup_block(action.block)
        if not entry:
            return [f"{indent}// ERROR: Unknown block '{action.block}'"]

        self._imports.add(entry.import_path)
        self._imports.add("net.minecraft.server.world.ServerWorld")

        return [
            f"{indent}((ServerWorld) {player_var}.getWorld()).setBlockState("
            f"{player_var}.getBlockPos(), {entry.java_ref}.getDefaultState());"
        ]

    # -- if ----------------------------------------------------------------

    def _gen_if(self, action: IfBlock, player_var: str,
                indent: str) -> List[str]:
        """
        Generate a Java if-block.  For v0.1 the condition is passed through
        as a comment with a placeholder — full condition transpilation is
        planned for v0.2.
        """
        lines = [
            f"{indent}// Minethon condition: {action.condition}",
            f"{indent}if (/* {action.condition} */ true) {{",
        ]
        deeper = indent + "    "
        for child in action.body:
            lines.extend(self._gen_action(child, player_var, deeper))
        lines.append(f"{indent}}}")
        return lines
