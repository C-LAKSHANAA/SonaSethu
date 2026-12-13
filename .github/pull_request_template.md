# Pull Request Template

## What changed
<!-- Concise description of changes -->

## How it was tested
<!-- Unit tests, integration tests, manual verification -->

## Did anything in contracts/ change?
<!-- If yes, list the changes and label this PR with 'contract' -->

## Checklists
- [ ] Tests pass and golden J-1042 case passes (if applicable)
- [ ] No floating-point use for weights, purity, percentages or money
- [ ] No LLM arithmetic (all numbers from code or tool results)
- [ ] No agent token path to lock/attest/confirm/payment endpoints
- [ ] No karigar shown less than his own data or jeweller sees other jewellers' data
- [ ] Only edited my own directories (or requested approval for contracts/)
- [ ] No secrets or personal data in code or logs
- [ ] Nothing auto-approves or treats silence as consent
- [ ] Wording flags numbers, not people
