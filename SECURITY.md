# Security policy

## Reporting a vulnerability

Please report a vulnerability privately, not in a public issue or pull request: on this
repository's GitHub page, open the **Security** tab and choose **Report a vulnerability**
(GitHub's private vulnerability reporting). Describe what is affected, how to reproduce it and
the plugin version (`plugins/manager-plugin/.claude-plugin/plugin.json`).

Reports are handled on a best-effort basis; there is no guaranteed response time.

## Scope

In scope: what the plugin runs on users' machines, that is its hooks
(`plugins/manager-plugin/hooks/`) and the scripts its skills run
(`plugins/manager-plugin/skills/*/scripts/`), for example a hook that writes where it should not,
lets a refused command through or runs code from an untrusted file.

Out of scope: Claude Code itself (report those to Anthropic), and the test and eval files
(`test_*.py` anywhere, `plugins/manager-plugin/evals/`, `dev/`), which only run on a developer's
request.

Only the latest version is supported.
