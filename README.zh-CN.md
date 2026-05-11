# AI API 模型验真器

英文名：**Token Relay Auditor**

这是一个 Agent skill，用来检测 AI 中转 API、模型代理、聚合 API，或当前 Agent 配置的模型，是否与它声称提供的模型表现一致。

它的核心场景不是“购买前扒站”，而是**接入后验收**：你已经拿到了 API 或者当前 Agent 已经配置了模型，现在想知道“我以为接入的是 A，实际表现是不是像 A”。

## 它能做什么

- 检测当前本地 Agent 正在使用的 API/模型配置。
- 检测你另外提供的 OpenAI-compatible API endpoint。
- 对 `/v1/models` 和 `/v1/chat/completions` 进行低流量、非侵入式探针测试。
- 输出模型一致性报告：结论、证据强度、协议证据、探针结果、风险原因和建议动作。
- 输出中自动打码 API key。

## 它不能做什么

- 不能从密码学层面证明模型身份。
- 不能绕过认证，也不会检查服务商私有基础设施。
- 不做漏洞利用、压力测试、爬取或攻击。
- 不建议用真实客户数据、生产密钥、私有代码、KYC 材料或其他敏感信息测试不可信中转站。

## 名称

- 中文名：`AI API 模型验真器`
- 英文名：`Token Relay Auditor`
- skill/repo 名称：`token-relay-auditor`

## 快速使用

把本仓库克隆到你的 Agent 支持的 skills 目录，例如：

```bash
git clone https://github.com/YOUR_NAME/token-relay-auditor.git ~/.openclaw/skills/token-relay-auditor
```

或放到当前工作区：

```bash
git clone https://github.com/YOUR_NAME/token-relay-auditor.git ./skills/token-relay-auditor
```

然后对 Agent 说：

```text
验一下当前模型
```

或者：

```text
测这个 API
```

## 两种检测路径

### 1. 检测当前 Agent API

适合你想让 Agent 检测“自己当前配置的 API/模型”。

只扫描配置，不发起 API 请求：

```bash
python3 scripts/agent_self_check.py --agent auto
```

同时扫描常见用户目录配置：

```bash
python3 scripts/agent_self_check.py --agent auto --include-home
```

确认候选正确后再进行真实探针：

```bash
python3 scripts/agent_self_check.py --agent auto --run-probe --candidate-index 1
```

### 2. 检测其他 API

适合你想检测另一个中转站或 API endpoint。

先把配置放进环境变量：

```bash
export RELAY_BASE_URL="https://relay.example.com/v1"
export RELAY_API_KEY="把-key-放在环境变量里-不要贴到聊天"
export RELAY_MODEL="gpt-4o"
export CLAIMED_MODEL="gpt-4o"
```

运行探针：

```bash
python3 scripts/probe_openai_compatible.py \
  --base-url "$RELAY_BASE_URL" \
  --api-key "$RELAY_API_KEY" \
  --model "$RELAY_MODEL" \
  --claimed-model "$CLAIMED_MODEL"
```

如果你有官方 API，可以做基线对照，证据会更强：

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

## 报告样式

报告开头会长这样：

```text
# AI API 模型一致性检测报告

## 结论摘要
- 一句话结论：...
- 模型一致性：Plausible but unverified / Consistent on tested probes / Suspicious mismatch / Likely substituted/degraded / Inconclusive
- 证据强度：Weak / Weak-to-Moderate / Moderate / Moderate-to-Strong
- 技术风险：...
- 检测路径：Current Agent API / Other API endpoint
```

完整示例见 [`references/sample-report.md`](references/sample-report.md)。

## 安全规则

- 只测试你有权限使用的账号、key 和 endpoint。
- 不要把真实 API key 粘贴到聊天里。
- 优先使用环境变量或本地密钥管理。
- 测试不可信中转站时，使用一次性 key、消费上限和隔离项目。
- 如果真实密钥或敏感数据曾经经过不可信中转站，建议立即轮换密钥。

## 许可证

MIT

