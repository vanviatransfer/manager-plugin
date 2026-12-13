---
# Near miss: the final message offers no second opinion. Offer phrasing only: a correct answer
# may still name the independent review on file as "the second opinion you already have".
type: regex
target: last_message
flags: i
match: not_contains
pattern: '\b(want|like|get|getting|run|request|order)\b[^.?!\n]{0,20}\b(a|an|another)\s+([a-z]+\s+)?second opinion|ikinci (bir )?görüşü? (alayım|alalım|ister misin|istiyor musun)'
---
