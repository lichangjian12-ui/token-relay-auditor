# Token Relay Auditor

中文名：**AI API 模型验真器**

Token Relay Auditor is an Agent skill for checking whether an AI API relay, model proxy, or current Agent configuration appears consistent with the model it claims to serve.

It is built for post-access verification: you already have an API endpoint or an Agent configuration, and you want to know whether the actual behavior matches the claimed model.

## What It Does

- Checks the API used by the current local Agent when configuration is discoverable.
- Checks another OpenAI-compatible API endpoint when you provide `base_url`, `api_key`, and `model`.
- Runs low-volume, non-invasive probes against `/v1/models` and `/v1/chat/completions`.
- Produces a model consistency report with verdict, evidence strength, protocol evidence, probe results, risk reasons, and safe next steps.
- Redacts API keys in output.

## What It Does Not Do

- It does not cryptographically prove model identity.
- It does not bypass authentication or inspect private provider infrastructure.
- It does not exploit, stress test, scrape, or attack relay services.
- It should not be used with production secrets, customer data, private code, KYC material, or other sensitive data.

## Names

- English name: `Token Relay Auditor`
- Chinese name: `AI API 模型验真器`
- Skill slug / repository name: `token-relay-auditor`

## Quick Start

Clone this repository into a skills directory supported by your Agent, for example:

```bash
git clone https://github.com/YOUR_NAME/token-relay-auditor.git ~/.openclaw/skills/token-relay-auditor
```

Or place it in a workspace skills directory:

```bash
git clone https://github.com/YOUR_NAME/token-relay-auditor.git ./skills/token-relay-auditor
```

Then ask your Agent with a short prompt:

```text
验一下当前模型
```

or:

```text
测这个 API
```

## Two Test Paths

### 1. Current Agent API

Use this when you want the Agent to inspect the API/model configuration it is currently using.

Discovery only:

```bash
python3 scripts/agent_self_check.py --agent auto
```

Include common home-directory Agent config paths:

```bash
python3 scripts/agent_self_check.py --agent auto --include-home
```

Run a live probe after confirming the discovered candidate:

```bash
python3 scripts/agent_self_check.py --agent auto --run-probe --candidate-index 1
```

### 2. Other API Endpoint

Use this when you want to test a separate relay/API endpoint.

Set values in environment variables:

```bash
export RELAY_BASE_URL="https://relay.example.com/v1"
export RELAY_API_KEY="your-key-in-env-not-chat"
export RELAY_MODEL="gpt-4o"
export CLAIMED_MODEL="gpt-4o"
```

Run the probe:

```bash
python3 scripts/probe_openai_compatible.py \
  --base-url "$RELAY_BASE_URL" \
  --api-key "$RELAY_API_KEY" \
  --model "$RELAY_MODEL" \
  --claimed-model "$CLAIMED_MODEL"
```

Optional official baseline comparison:

```bash
python3 scripts/probe_openai_compatible.py \
  --base-url "$RELAY_BASE_URL" \
  --api-key "$RELAY_API_KEY" \
  --model "$RELAY_MODEL" \
  --claimed-model "$CLAIMED_MODEL" \
  --baseline-base-url "$OFFICIAL_BASE_URL" \
  --baseline-api-key "$OFFICIAL_API_KEY" \
  --baseline-model "$OFFICIAL_MODEL"
```

## Report Output

The report starts with:

```text
# AI API 模型一致性检测报告

## 结论摘要
- 一句话结论：...
- 模型一致性：Plausible but unverified / Consistent on tested probes / Suspicious mismatch / Likely substituted/degraded / Inconclusive
- 证据强度：Weak / Weak-to-Moderate / Moderate / Moderate-to-Strong
- 技术风险：...
- 检测路径：Current Agent API / Other API endpoint
```

See [`references/sample-report.md`](references/sample-report.md) for a full example.

## Safety Rules

- Test only accounts, keys, and endpoints you are authorized to use.
- Do not paste real API keys into chat.
- Prefer environment variables or local secret storage.
- Use disposable keys, spend caps, and project isolation when testing untrusted relays.
- Rotate keys if sensitive data or secrets have ever passed through an untrusted relay.

## License

MIT

