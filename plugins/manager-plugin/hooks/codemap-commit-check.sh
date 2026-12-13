#!/bin/sh
# manager-plugin: the commit check alone. A hook of its own until 1.0.4; since 1.0.5 hooks.json
# runs tool-checks.sh, which runs it with the other checks in one process. Sourced under this
# name, tool-checks.sh runs only this check, for any tool (kept for the tests and direct runs).
. "${0%[/\\]*}/tool-checks.sh"
