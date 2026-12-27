# Actions for inscription

- `yidam query 'inscription -found-at-> site'`: inscriptions by findspot
- `yidam query 'inscription -attests-> sign-sequence'`: where a sequence occurs
- `yidam query 'inscription -attests[preservation=whole]-> sign-sequence'`: sequences read whole; `doubtful` and `part-lost` are the other grades
- `yidam query 'sign-sequence <-attests[preservation!=whole]- inscription'`: texts where a sequence is doubtful or has lost a sign
- `yidam query 'inscription -attests[preservation?]-> sign-sequence'`: sequences whose link is not graded yet
- `yidam query 'hypothesis -rests-on-> inscription'`: what has been argued from a text
- `yidam query 'inscription <-challenged-by- hypothesis'`: what a text counts against
- `yidam query 'inscription[#^rests-on>=2]'`: texts that two or more hypotheses rest on
