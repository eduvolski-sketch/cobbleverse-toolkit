# Public release validation — V1.6F

Date: 2026-11-29. No GitHub publication performed. Tests use synthetic records unless explicitly stated otherwise.

| Check | Result |
|---|---|
| Original unchanged V1.6F baseline | 242 passed: JavaScript 149, reader 72, desktop unit 6, selection 5, images 10 |
| Public source | 242 passed, same suite totals |
| Native desktop lifecycle | 8/8 passed on the rebuilt executable with isolated settings and synthetic saves |
| Image service / WebView2 | Passed: party, PC and Pokédex; normal/shiny isolation, specific bias priority, base approximation and Dragon type; images added after launch |
| Original game data in desktop tests | Synthetic fixture hashes, bytes and mtimes unchanged |
| Native PNG | Export decoded; only three authorized metrics |
| Real Minecraft / real multiplayer | Not executed / not homologated |

Six catalogue-dependent JavaScript assertions were adjusted because restricted data were intentionally excluded: default prices (two checks), Wooloo's locally configured blacklist, expanded biome tag membership, overridden spawn weight and installed-mod filename lookup. The manifest test now supplies an explicit synthetic known-mod fixture. Original baseline logs were retained privately; no failing assertion was removed to conceal an application error. Public tests still total 242. Initial restricted-environment HTTP tests returned WinError 10013; rerunning with localhost permission passed. A first native attempt exited before ready; a complete repeat passed all eight lifecycle checks. These initial attempts are retained in the private audit, not described as passing.

## Eight desktop checks

1. EXE opens a dedicated named native window and bundled Python service.
2. duplicate exits with code 2; existing window retained.
3. graceful close; no owned processes remain.
4. PNG export in WebView2 and manual-world restart path.
5. reopen preserves browser data, favorites, selected world and monitor intervals.
6. native window close message stops service and WebView processes.
7. abrupt owner termination also leaves no tracked backend/WebView process.
8. synthetic profile files byte/hash/mtime unchanged.

## Resource sample

Synthetic administrative page, Minecraft closed, 12.007 seconds. Summed CPU: 0.25 seconds, 2.0821% of one core. Peak summed working set: 463851520 bytes; private bytes: 362930176. Shared pages may be counted more than once. This is a short sample on one Windows machine, not a performance guarantee.

Screenshots use PlayerOne and repeated synthetic UUIDs. Image decode tests use generated 2×3 colored rectangles, not Pokémon artwork. Default personal AppData is deliberately not used during validation. Different Windows installations and real multiplayer remain coverage gaps.
