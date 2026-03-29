"""
Minethon v0.1 — Registry / Mapping Layer (Ebene D)

Maps simple English DSL names to their real Fabric/Minecraft Java references.
This is the "dictionary" that lets users write `diamond` instead of `Items.DIAMOND`.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional


# ---------------------------------------------------------------------------
# Data classes for registry entries
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ItemEntry:
    """A Minecraft item known to Minethon."""
    dsl_name: str          # Name the user writes in .minethon  (e.g. "diamond")
    java_ref: str          # Java constant                      (e.g. "Items.DIAMOND")
    import_path: str       # Required import                    (e.g. "net.minecraft.item.Items")
    display_name: str = "" # Human-readable label for errors


@dataclass(frozen=True)
class BlockEntry:
    """A Minecraft block known to Minethon."""
    dsl_name: str
    java_ref: str
    import_path: str
    display_name: str = ""


@dataclass(frozen=True)
class EntityEntry:
    """A Minecraft entity known to Minethon."""
    dsl_name: str
    java_ref: str
    import_path: str
    display_name: str = ""


# ---------------------------------------------------------------------------
# The Registry itself
# ---------------------------------------------------------------------------

class Registry:
    """
    Central lookup table that resolves DSL identifiers to Java references.

    Usage:
        reg = Registry()
        entry = reg.lookup_item("diamond")
        # -> ItemEntry(dsl_name='diamond', java_ref='Items.DIAMOND', ...)
    """

    def __init__(self) -> None:
        self._items: Dict[str, ItemEntry] = {}
        self._blocks: Dict[str, BlockEntry] = {}
        self._entities: Dict[str, EntityEntry] = {}
        self._load_defaults()

    # -- public API ---------------------------------------------------------

    def lookup_item(self, name: str) -> Optional[ItemEntry]:
        return self._items.get(name.lower())

    def lookup_block(self, name: str) -> Optional[BlockEntry]:
        return self._blocks.get(name.lower())

    def lookup_entity(self, name: str) -> Optional[EntityEntry]:
        return self._entities.get(name.lower())

    def lookup_any(self, name: str):
        """Try all registries and return the first match (or None)."""
        return (
            self.lookup_item(name)
            or self.lookup_block(name)
            or self.lookup_entity(name)
        )

    def all_item_names(self):
        return list(self._items.keys())

    def all_block_names(self):
        return list(self._blocks.keys())

    def all_entity_names(self):
        return list(self._entities.keys())

    # -- internal -----------------------------------------------------------

    def _register_item(self, dsl_name: str, java_ref: str,
                       import_path: str = "net.minecraft.item.Items",
                       display_name: str = ""):
        self._items[dsl_name.lower()] = ItemEntry(
            dsl_name=dsl_name.lower(),
            java_ref=java_ref,
            import_path=import_path,
            display_name=display_name or dsl_name,
        )

    def _register_block(self, dsl_name: str, java_ref: str,
                        import_path: str = "net.minecraft.block.Blocks",
                        display_name: str = ""):
        self._blocks[dsl_name.lower()] = BlockEntry(
            dsl_name=dsl_name.lower(),
            java_ref=java_ref,
            import_path=import_path,
            display_name=display_name or dsl_name,
        )

    def _register_entity(self, dsl_name: str, java_ref: str,
                         import_path: str = "net.minecraft.entity.EntityType",
                         display_name: str = ""):
        self._entities[dsl_name.lower()] = EntityEntry(
            dsl_name=dsl_name.lower(),
            java_ref=java_ref,
            import_path=import_path,
            display_name=display_name or dsl_name,
        )

    def _load_defaults(self) -> None:
        """Populate the v0.1 starter registry."""

        # ── 5 Items ──────────────────────────────────────────────────────
        self._register_item("diamond",       "Items.DIAMOND",        display_name="Diamond")
        self._register_item("iron_ingot",    "Items.IRON_INGOT",     display_name="Iron Ingot")
        self._register_item("gold_ingot",    "Items.GOLD_INGOT",     display_name="Gold Ingot")
        self._register_item("stick",         "Items.STICK",          display_name="Stick")
        self._register_item("apple",         "Items.APPLE",          display_name="Apple")

        # ── 3 Blocks ────────────────────────────────────────────────────
        self._register_block("stone",        "Blocks.STONE",         display_name="Stone")
        self._register_block("dirt",         "Blocks.DIRT",          display_name="Dirt")
        self._register_block("oak_log",      "Blocks.OAK_LOG",      display_name="Oak Log")

        # ── 3 Entities ──────────────────────────────────────────────────
        self._register_entity("zombie",      "EntityType.ZOMBIE",    display_name="Zombie")
        self._register_entity("skeleton",    "EntityType.SKELETON",  display_name="Skeleton")
        self._register_entity("creeper",     "EntityType.CREEPER",   display_name="Creeper")
