#!/usr/bin/env bash
# Install the pinned OpenCode CLI (2.4.4, arm64) that the published runs used, into tools/opencode-2.4.4/.
# 2.4.4 is not on npm; it ships inside the OpenCode desktop app. Install the desktop app (version with CLI 2.4.4) once,
# then run this. The copy is checked against the SHA-256 of the binary the published runs used.
set -euo pipefail
cd "$(dirname "$0")"
WANT=fe53045f928a697b5ea0c0343c64768fbb00218c38f7dbc0c184c3c6bd6dd3f1
SRC="${1:-$HOME/Library/Application Support/ai.opencode.desktop/cli/2.4.4-arm64/opencode-cli}"
[ -f "$SRC" ] || { echo "not found: $SRC (pass the path to an opencode 2.4.4 arm64 binary)" >&2; exit 1; }
GOT=$(shasum -a 256 "$SRC" | cut -c1-64)
[ "$GOT" = "$WANT" ] || { echo "SHA-256 mismatch: $GOT (want $WANT)" >&2; exit 1; }
mkdir -p opencode-2.4.4 && cp "$SRC" opencode-2.4.4/opencode && chmod +x opencode-2.4.4/opencode
opencode-2.4.4/opencode --version
