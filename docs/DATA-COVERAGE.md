# Public data coverage

Version: V1.6F, generated 2026-11-29. Source: Cobblemon 1.8.4+1.21.1 core JAR, SHA-256 `77c4866b2e4c38afb488ed09b62ffd2729ce291dc793fca9c055c087f0b03978`.

1,025 species; 0 complete, 1,025 partial, 0 lacking all basic data within this catalogue. 905 have an explicit implemented=true flag; missing flags are unknown, not proof of absence. 873 have direct core spawn rules (3,117 records). 54 species include regional forms. Forms, stats, abilities and evolution conditions are retained from the core data. Regional-bias form inheritance uses the unchanged V1.6F resolver.

No Cobbleverse overrides or addon variants; no resolved Minecraft/modpack biome tags; no pasture configuration, confirmed hourly yield or preloaded trade prices. Core item drops are production candidates only. Direct biome identifiers may generate locate commands; tags remain tags. Spawn weights are not probabilities. Both existing spawn scopes refer to the same core rules in this public build. Implementation flags describe the core, not proof that a species is obtainable in a particular world.

`js/pokedex-data.js` is readable, non-minified MPL-2.0 source, with per-record source JAR and entry path. `tools/build_public_catalog.py` reproduces it from the matching user-supplied JAR. No proprietary datapack or game JAR is distributed. The final interpretation of world datapacks, optional mods, herd/habitat spawns and mod configuration remains incomplete.
