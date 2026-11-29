# Cobbleverse Toolkit V1.6F

[Português brasileiro](README.pt-BR.md)

An independent, local Windows toolkit for Cobbleverse players. Generate commands, browse a local Pokédex, plan infrastructure and inspect saved player data without modifying Minecraft worlds. The interface is in Brazilian Portuguese. This is not an official Minecraft, Pokémon, Cobblemon, Modrinth or Cobbleverse product and is not endorsed by their owners.

## Public edition coverage

**This public package excludes the private modpack snapshot.** It includes 1,025 partial species records from Cobblemon 1.8.4 core under MPL-2.0; no species has complete modpack coverage. Cobbleverse datapack overrides, additional-mod variants, local production configuration and preset CobbleDollars prices are not redistributed. Both spawn scopes currently use core rules. A drop item is only a production candidate, not a confirmed pasture yield. Enter measured rates and prices manually. See [data coverage](docs/DATA-COVERAGE.md) and [third-party notices](THIRD-PARTY-NOTICES.md).

## Features

- Pokémon command editor, exploration and world commands; contextual favorites and command history.
- Searchable Pokédex, collection, keyboard shortcuts, automation guides, infrastructure and economic estimates.
- Read-only local world/player reader, session monitoring and manual world selection.
- Party and PC cards with optional local images; regional evolutionary-bias handling.
- Exactly three progression metrics: distinct captured species, highest current party/PC level, and average active-party level. Unknown values remain unknown; ownership is labeled separately from captured Pokédex records.
- Local charts and PNG export limited to those three metrics.

![Empty editor with no personal data](docs/screenshots/editor.png)

Screenshots use empty or synthetic records and the project's own placeholder, not redistributed Pokémon artwork.

![Synthetic administration](docs/screenshots/administration-synthetic.png)

## Requirements and installation

Windows x64 with .NET Framework 4.8 and the Microsoft Edge WebView2 Runtime installed. The portable package includes Python 3.12.10 and WebView2 SDK libraries; no separate Python installation is needed to run it. Runtime use is offline after prerequisites are installed. No account or hosted server is required.

Download the [V1.6F release](https://github.com/eduvolski-sketch/cobbleverse-toolkit/releases/tag/v1.6f), verify its SHA-256 against the accompanying checksum, and extract the whole folder to a user-writable location. Open `CobbleverseToolkit.exe`. Keep its dependencies and `toolkit/` together; the executable alone is insufficient.  Do not overlay a personal installation without a backup.

## Use and privacy

The administrative page discovers local Modrinth profiles and saved worlds. Select a world and player; update manually or enable monitoring. If discovery is inconclusive, use the manual folder alternative in settings. Saved data may lag behind the game until Minecraft saves. The tools remain usable through `toolkit/index.html` without the reader, but administration and automatic image indexing require the local service.

Settings, browser storage and snapshots persist under `%LOCALAPPDATA%/CobbleverseToolkit`. Use the application's export/import controls when transferring browser-origin data; file:// and desktop storage are different origins. Existing state in that location is reused, so this is not a second isolated installation by default. Never share that folder, saves or raw administrative exports publicly. The service binds only to `127.0.0.1`; it is not designed to protect against malicious software already running on the same computer. There is no application telemetry. Microsoft runtime/Windows diagnostics and updates are separate from the application.

## Local images

Place files beside the executable in `assets/pokemon/normal/` and `assets/pokemon/shiny/`. Both folders ship empty. PNG, WEBP, JPG and JPEG are supported. Examples: `0001 Bulbasaur.png`, `001-BULBASAUR.webp`, `Galarian Ponyta.png`, `Charizard Mega X.png`. Case, numeric prefixes and punctuation are normalized; ambiguous matches are reported rather than guessed. Shiny status comes exclusively from the folder. A confirmed evolutionary-bias form may use its same-species base image as an explicitly approximate representation; true regional/Mega/Gigantamax forms do not inherit this fallback. Use **Atualizar catálogo** in settings after adding images. No images are downloaded, renamed or modified. Obtain your own rights to any artwork you use or share.

## Build and tests

Install Python 3.12, Node.js (tests only), and Windows .NET Framework developer/compiler tooling. From this repository:

```powershell
python tools/prepare_dependencies.py ../deps
python desktop/build.py ../deps ../dist/Cobbleverse-Toolkit-V1.6F
node --test tests/*.test.cjs
python -m unittest discover -s reader -p "test_*.py"
python -m unittest discover -s desktop -p "test_*.py"
python -m unittest discover -s tests -p "test_*.py"
python tests/desktop-lifecycle-v16f.py ../dist/Cobbleverse-Toolkit-V1.6F/CobbleverseToolkit.exe
python tests/desktop-bias-v16f.py ../dist/Cobbleverse-Toolkit-V1.6F/CobbleverseToolkit.exe
```

Dependency preparation downloads only the two pinned archives in `dependencies.json`, checks SHA-256 and extracts build libraries. Building requires an empty output directory outside the repository. Runtime never downloads them. Close other Toolkit instances before desktop tests; tests use synthetic worlds and isolated state. Do not run image-insertion tests on your personal distribution. Source archives must exclude builds, personal data and test-generated screenshots/reports. The included readable catalogue is sufficient to build; regeneration is optional and requires your own legally obtained matching Cobblemon JAR: `python tools/build_public_catalog.py PATH_TO_JAR .`.

## Compatibility and limitations

Target: Minecraft Java 1.21.1, Fabric, Cobbleverse 1.8.0 and Cobblemon 1.8.4. This is a compatibility target, not a guarantee for every modpack configuration. Real multiplayer has **not been fully validated**. Desktop test worlds are synthetic; those results do not certify real multiplayer or live Minecraft behavior. No Fabric mod, write integration, cloud service, ranking or account system is included. The executable is not digitally signed and Windows SmartScreen may display a warning. The Pokédex is partial and external documentation links require internet. The legacy in-app “Fontes e cobertura” link is not served by the restricted HTTP server; use `docs/DATA-COVERAGE.md` in the extracted folder.

## License, credits and bug reports

Original Toolkit code is offered under [MIT](LICENSE). Cobblemon-derived catalogue/fixtures retain MPL-2.0; the type chart retains Pokémon Showdown's MIT notice. Python and Microsoft components retain their own terms. The ZIP is **not entirely MIT**. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md). Pokémon and Minecraft names/trademarks belong to their respective owners.

Use the [Issues page](https://github.com/eduvolski-sketch/cobbleverse-toolkit/issues) for bug reports. Include Toolkit/Windows/game versions, steps, expected versus actual results and a **synthetic or redacted** example. Never upload real worlds, player UUIDs, inventories, coordinates, credentials, personal paths or unredacted logs. For security concerns, use GitHub private vulnerability reporting from the Security tab. No periodic update schedule is promised.

See [local image naming](docs/LOCAL-IMAGES.md) for Galar, Alola, Hisui, Paldea, Mega X and Mega Y examples.

MPL-2.0 corresponding source: [readable catalogue at v1.6f](https://github.com/eduvolski-sketch/cobbleverse-toolkit/blob/v1.6f/js/pokedex-data.js), also bundled as `toolkit/js/pokedex-data.js`; [extractor](https://github.com/eduvolski-sketch/cobbleverse-toolkit/blob/v1.6f/tools/build_public_catalog.py).
