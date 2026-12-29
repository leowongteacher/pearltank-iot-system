---
trigger: always_on
description: "Project safety, SSOT boundary, and permission rules for Pearl Tank IoT."
---

# Project Safety and Permissions

Follow these rules for all work in this repository:

## Workspace and sensitive files

- Stay within the opened workspace (`c:\Projects\pearltank-iot-system`). Do not access files or directories outside it unless explicitly requested by the user.
- Do not read, display, copy, or transmit `.git/**`, files matching `*.env*`, `*.pem`, `*.key`, `wokwi.token`, or `WOKWI_CLI_TOKEN` values.
- Treat `archive/` as strictly read-only historical archive — never cite it as engineering truth and never delete its files.
- Do not modify or delete official proposal originals in `proposal/*.docx` unless explicitly requested by the user.
- Do not modify `.vscode/**`, `.idea/**`, or `.git/**`.
- Do not work around these restrictions using shell commands, scripts, alternate paths, or another tool.

## Terminal and Git operations

- Do not run `git push` or any equivalent command that publishes local changes to a remote without explicit user instruction.
- Before running any `rm` / recursive delete command, ask the user and wait for confirmation.
- Before running `git reset`, `git clean`, `git checkout`, or `git restore`, ask the user and wait for confirmation.
- Apply the same restrictions when these commands appear in scripts, command chains, or with additional options.

## SSOT discipline

- Never hand-edit auto-generated files (`docs/interactive-wiring-guide.html`, `firmware/hal/board_pins.h`, `firmware/selftest/selftest.ino`, `wokwi/*`, `hardware/sim/*.cir`); edit `hardware/wiring.yaml` and regenerate via `scripts/`.
- If a task conflicts with these rules or a safety red line in `AGENTS.md`, stop and explain the conflict instead of bypassing a restriction.
