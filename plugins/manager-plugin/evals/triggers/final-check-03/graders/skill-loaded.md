---
# Half of the trigger: the session loads the final-check skill. The case triggers when this grader
# or `critic-dispatched` passes; the runner ANDs graders, so rate.py scores that OR.
type: tool_used
tool: Skill
input_match: '"skill":\s*"(manager-plugin:)?final-check"'
min: 1
---
