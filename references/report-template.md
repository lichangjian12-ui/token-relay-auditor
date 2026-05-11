# AI API Model Consistency Report Template

## Executive Summary

- One-line verdict:
- Model consistency verdict: `Consistent on tested probes | Plausible but unverified | Suspicious mismatch | Likely substituted/degraded | Inconclusive`
- Confidence: `Weak | Weak-to-Moderate | Moderate | Moderate-to-Strong | Strong`
- Recommended action:

## Verdict

- Overall risk: `Low | Medium | High | Critical | Inconclusive`
- Model consistency verdict: `Consistent on tested probes | Plausible but unverified | Suspicious mismatch | Likely substituted/degraded | Inconclusive`
- Claimed/requested model:
- Baseline model, if tested:
- Data-supply-chain risk: `Low | Medium | High | Critical | Unknown`
- Recommended action: continue with limits / avoid / rotate keys / request vendor proof / use official API.

## Scope

- Provider:
- Base URL:
- Claimed model(s):
- Agent/tool using the API:
- Target path: `Current Agent API | Other API endpoint`
- Pricing:
- Tested date:
- Test account/key custody:
- Official baseline available: yes/no.

## Evidence Table

| Category | Evidence | Strength | Interpretation |
|---|---|---|---|
| Pricing |  | Weak/Moderate/Strong |  |
| Legal/privacy |  | Weak/Moderate/Strong |  |
| API protocol |  | Weak/Moderate/Strong |  |
| Baseline comparison |  | Weak/Moderate/Strong |  |
| Behavior probes |  | Weak/Moderate/Strong |  |
| Feature support |  | Weak/Moderate/Strong |  |
| Data handling |  | Weak/Moderate/Strong |  |

## Key Findings

1. Finding:
   Evidence:
   Impact:
   Confidence:

2. Finding:
   Evidence:
   Impact:
   Confidence:

## Reproducible Tests

- Commands run:
- Prompt set:
- Parameters:
- Number of runs:
- Notable raw fields: returned `model`, `usage`, `system_fingerprint`, status codes.

## Risk Notes

- Do not send sensitive data through this relay unless legal, security, and vendor review are complete.
- If any real secret was sent, rotate it.
- If the provider collected KYC material without a clear legal basis and privacy policy, treat it as high risk.

## Next Steps

- Ask vendor for official reseller proof, data processing terms, retention policy, and model routing explanation.
- Run official-baseline paired probes if not already done.
- Set spend caps and isolate keys before any further testing.
- Prefer official APIs or reputable cloud marketplaces for production workloads.
- Enable continuous monitoring only if the user explicitly wants recurring canary checks.
