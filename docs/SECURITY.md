# Local security and privacy review

The service binds 127.0.0.1 only. Host/origin checks, a per-session random API token and JSON size limits restrict browser access. /api/session initializes a local session; tokens are not a defense against malicious local programs. The service is not suitable for LAN/Internet exposure and has no account authentication.

World inputs are opened read-only. Reader outputs/history must resolve outside the game/profile. Bounded NBT parsing, file identity/mtime/hash checks and availability states prevent treating incomplete reads as complete. Path checks and image format/signature/size restrictions limit image access to the authorized normal/shiny roots; no automatic image downloads. There remains a local filesystem race risk if another process deliberately swaps files after checks; this is not a hostile-user sandbox.

Snapshots may contain private UUIDs, inventory, coordinates and party/PC information. Keep them local. PNG chart rendering selects only the three progression indicators plus nickname/date; automated tests check exclusion of species, inventories and technical attributes. Existing personal data are not bundled.

No Toolkit telemetry, analytics endpoint or embedded credential was found in the reviewed source. Local session tokens are generated at runtime. External documentation links are intentional user navigation. Microsoft WebView2 and Windows may independently update or diagnose their own components, outside this code's control.

Report vulnerabilities privately to the maintainer. Use GitHub private vulnerability reporting on the repository Security tab; do not attach personal saves to public issues. This source review and automated testing are not a penetration-test certification.
