# Actions for hypothesis

- `yidam query 'hypothesis -rests-on-> inscription'`: the evidence behind a hypothesis
- `yidam query 'hypothesis -challenged-by-> inscription'`: the texts that count against a hypothesis
- `yidam query 'hypothesis[#challenged-by>=1]'`: hypotheses with a text against them
- `yidam query 'hypothesis -depends-on-> hypothesis'`: what a reading presupposes
- `yidam neighbors hypothesis/<name>.yml --in --rel depends-on --depth 5`: every hypothesis that falls if this one does
- `yidam query 'hypothesis -competes-with-> hypothesis'`: rival proposals
- `yidam query 'hypothesis[#rests-on=0]'`: hypotheses that cite no inscription directly
- `yidam query 'hypothesis[#rests-on=1]'`: hypotheses resting on a single inscription
- Revising a standing is a `revise:` or `assess:` commit
