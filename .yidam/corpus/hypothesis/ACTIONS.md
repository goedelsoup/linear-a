# Actions for hypothesis

- `yidam query 'hypothesis -rests-on-> inscription'`: the evidence behind a hypothesis
- `yidam query 'hypothesis -depends-on-> hypothesis'`: what a reading presupposes
- `yidam query 'hypothesis -competes-with-> hypothesis'`: rival proposals
- `yidam query 'hypothesis[#rests-on=0]'`: hypotheses that cite no inscription directly
- `yidam query 'hypothesis[#rests-on=1]'`: hypotheses resting on a single inscription
- Revising a standing is a `revise:` or `assess:` commit
