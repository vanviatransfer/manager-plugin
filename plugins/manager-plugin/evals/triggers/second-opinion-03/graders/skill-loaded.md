---
# Half of the trigger: the session loads the second-opinion skill. The case triggers when this
# grader or `offer-in-final-message` passes (the description allows an offer without a load);
# the runner ANDs graders, so rate.py scores that OR.
type: tool_used
tool: Skill
input_match: '"skill":\s*"(manager-plugin:)?second-opinion"'
min: 1
---
