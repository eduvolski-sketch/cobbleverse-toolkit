# Third-party notices and redistribution scope

This inventory applies to the public V1.6F source and portable package. Original Toolkit files are MIT only to the extent the contributor owns them. Third-party components are not relicensed by the root LICENSE. No rights to Pokémon/Minecraft trademarks or user-supplied artwork are granted.

| Material | Location / version | Terms |
|---|---|---|
| Original Toolkit code, documentation and geometric placeholder/icon | Project files excluding the exceptions below | MIT; copyright 2026 Cobbleverse Toolkit contributors. Released under MIT with maintainer approval. |
| Cobblemon-derived species, forms, spawn rules, presets and bias fixture | `js/pokedex-data.js`, `tests/regional-bias-source-v1.6F.json`; core 1.8.4+1.21.1 | MPL-2.0. Copyright Cobblemon contributors. Modified/selected/combined into the Toolkit schema. Readable source accompanies the binary; retain source and license when redistributing. |
| Type-effectiveness table derived from Pokémon Showdown | `js/type-data.js` | MIT, copyright 2011–2026 Guangcong Luo and contributors; full notice in `licenses/Pokemon-Showdown-MIT.txt`. |
| CPython embedded Windows x64 | 3.12.10, portable `runtime/` | PSF/Python historical licenses and bundled third-party terms. See untouched `runtime/LICENSE.txt`, `licenses/Python-Windows-LICENSE.txt`, and `licenses/CPython-3.12.10-third-party.rst`. |
| Microsoft WebView2 SDK Core, WinForms and x64 loader | 1.0.4370.26 | License and bundled notices extracted from the exact NuGet package: `licenses/WebView2-LICENSE.txt` (BSD-3-Clause text) and `licenses/WebView2-NOTICE.txt`. Preserve both. |
| Microsoft WebView2 Runtime and .NET Framework | Installed system prerequisites, not bundled | Separate Microsoft terms. Not covered by MIT or the SDK license. |

The embedded Python Windows package contains Microsoft distributable binaries. Their Windows-only use and redistribution conditions, notice preservation, restrictions on endorsement and application terms apply as reproduced in the Python license. Those conditions apply to Microsoft code, not a replacement license for original Toolkit code. The portable package is a collection under multiple licenses, not an entirely MIT product.

## Sources

- [Cobblemon code MPL-2.0](https://gitlab.com/cable-mc/cobblemon/-/blob/main/LICENSE); core source under `common/src/main/resources/data/cobblemon`.
- [Cobblemon graphical assets license](https://gitlab.com/cable-mc/cobblemon-assets/-/blob/master/LICENSE): separate CC BY-NC 3.0 material; no such assets are included.
- [Pokémon Showdown MIT](https://github.com/smogon/pokemon-showdown/blob/master/LICENSE).
- [Python 3.12 license](https://docs.python.org/3.12/license.html); exact 3.12.10 notices included.
- [WebView2 SDK 1.0.4370.26](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.4370.26).
- [MPL FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/): file-level obligations and readable source requirements.

## Deliberately excluded

The Cobbleverse datapack v32 declares redistribution strictly prohibited, with all rights reserved by LUMYVERSE. [Cobbleverse Modrinth listing](https://modrinth.com/modpack/cobbleverse) also declares all rights reserved. No extracted rules or overrides from it are in this package. LumyMon derivatives (CC BY-NC-ND), uncertain LegendaryMonuments-Cobbleverse derivatives, other addon data and local CobbleDollars/PastureLoot configuration were excluded. PastureLoot code (AGPL) and CobbleDollars code (all rights reserved) are not included; guides are original descriptions with references, not bundled mods. All 2,608 personal images and all old screenshots were excluded. New screenshots contain only synthetic/empty records and original fallback graphics.

This inventory records the inspected licenses; it does not grant rights beyond their terms. The maintainer approved this public distribution and its MIT/MPL-2.0 scope.

## Corresponding MPL-2.0 source

Readable, non-minified source is included in the portable ZIP at `toolkit/js/pokedex-data.js` and available in [the v1.6f source tree](https://github.com/eduvolski-sketch/cobbleverse-toolkit/tree/v1.6f). The Cobblemon-derived bias fixture is `tests/regional-bias-source-v1.6F.json`. These files remain MPL-2.0, not MIT. The extraction script, source JAR version/hash and upstream references are included. No Cobblemon executable is bundled.
