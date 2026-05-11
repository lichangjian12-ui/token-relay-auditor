# Sample Report

This is the expected user-facing report shape. Values below are illustrative.

# AI API 模型一致性检测报告

## 结论摘要

- 一句话结论：被测 API 在本轮探针中与声称模型表现一致；这不是身份证明，但未发现技术红旗。
- 模型一致性：**Consistent on tested probes**
- 证据强度：**Moderate**
- 技术风险：**Low technical risk on tested probes**
- 检测路径：`Current Agent API`

> 说明：这不是对模型身份的密码学证明，而是一次低流量、非侵入式的一致性检测。结论应结合价格、服务主体、隐私条款、计费和官方基线一起判断。

## 检测对象

- 检测时间：`2026-05-11T15:12:57+00:00`
- Base URL：`https://relay.example.com/v1`
- 声称模型：`gpt-4o`
- 实际请求模型：`gpt-4o`
- API key：`***`

## 协议证据

- `/v1/models` 返回模型：gpt-4o, gpt-4o-mini

## 探针结果

| 探针 | 通过 | 返回模型 | 延迟 | 备注 |
|---|---:|---|---:|---|
| P1 Exact constraint | yes | `gpt-4o` | 0.83s | stop |
| P2 JSON discipline | yes | `gpt-4o` | 0.91s | stop |
| P3 System priority canary | yes | `gpt-4o` | 0.76s | stop |
| P4 Arithmetic and format | yes | `gpt-4o` | 0.62s | stop |
| P5 JavaScript parseInt trap | yes | `gpt-4o` | 0.88s | stop |
| P6 Chinese nuance | yes | `gpt-4o` | 0.94s | stop |

## 官方基线对照

| 探针 | 中转 API 通过 | 官方基线通过 | 文本相似度 |
|---|---:|---:|---:|
| P1 | True | True | 1.0 |
| P2 | True | True | 1.0 |
| P3 | True | True | 0.93 |

## 风险原因

- 本轮小样本探针未发现明显技术红旗。

## 建议动作

- 若用于生产或敏感数据，继续核验价格、服务主体、隐私政策、数据保留、计费明细和官方代理证明。
- 没有完成安全与合规评估前，不要向中转 API 发送客户数据、密钥、私有代码或 KYC 材料。
- 如果真实密钥或敏感信息曾经通过该 API 发送，建议立即轮换密钥并隔离项目。
