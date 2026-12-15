# Agent Relay

[English](README.md) · **简体中文**

**让 Grok 和 Antigravity 独立复核同一段代码，也可以各自回答不同的问题。** 这个 macOS 命令行工具在请求前检查额度，支持并行调用，并用 JSON 分别返回结论、证据和未确认项。

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/delegate.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

| 目标 | 标准输入 | 适用场景 |
| --- | --- | --- |
| `grok` / `agy` | 纯文本 | 单个助手复核 |
| `both` | 纯文本 | 两个助手独立复核同一份材料 |
| `split` | 包含 `grok` 和 `agy` 两个字符串值的 JSON 对象 | 分开提问，分别返回报告 |

## 快速开始

使用 Python 3.10 或更高版本。Python 脚本只依赖标准库。以下命令适用于 Bash 或 Zsh。

~~~sh
git clone https://github.com/GitZhangChi/agent-relay.git
cd agent-relay
~~~

先离线试跑。测试使用模拟调用。第二条命令故意少传一项任务，用来验证工具会在联系提供方前拒绝不完整的输入。

~~~sh
python3 scripts/test_delegate.py
printf '%s' '{"grok":"Review the condition"}' | python3 scripts/delegate.py split
~~~

~~~json
{"status": "takeover", "error": "expected_grok_and_agy"}
~~~

示例按预期以状态码 2 退出。发起真实复核前，先检查下方条件。

## 首次在线复核前

在 macOS 上登录所选 CLI，核对 [delegate.py](scripts/delegate.py) 中的 `MODELS` 与可用模型，并确认 CLI 支持 `usage --json`。下方示例会将文本发送给外部提供方并消耗额度，请仅使用获准外发的内容。

- **Grok** · 适配器要求 Premium 周额度报告，且已使用的按量付费金额为零。
- **Antigravity** · 适配器检查 Gemini 周额度和五小时额度，自定义模型提供方配置会阻止请求。
- **额度保留** · 任一受检窗口剩余额度低于 15% 时跳过该提供方。预检查无法保证最终费用。

~~~sh
printf '%s' 'Review this Python condition: x > 0 and x < 0' | python3 scripts/delegate.py both
printf '%s' '{"grok":"Explain HTTP 304","agy":"Explain HTTP 204"}' | python3 scripts/delegate.py split
~~~

## 如何读结果

分发后返回各提供方的报告数组。分别检查每项 `status`。提示词要求中文回答。下方是第一条例子中 `result` 字段的结构示意。

~~~json
{
  "summary": "对于普通整数，这个条件恒为假。",
  "evidence": ["同一个整数无法同时大于零且小于零。"],
  "unknowns": ["需要确认业务是否希望排除零。"]
}
~~~

| 退出码 | 处理方式 |
| --- | --- |
| `0` | 检查每项结果和警告。 |
| `1` | 至少一个提供方未完成。保留成功结果，按错误阶段排查。 |
| `2` | 核对参数、JSON 键名与 96 KiB 输入上限。 |

## 工作区权限与隐私

默认进行文本复核。只有获得明确修改授权时才对单个提供方使用 `--workspace DIR`。工作目录本身无法隔离权限。出现 `verify_before_retry` 时，先检查实际改动。

工具将指标写入 `~/.local/state/agent-relay/usage.jsonl`，不记录结果正文。输入过滤依赖规则匹配，请勿在提示词中放入凭据或保密材料。

## 作为 Agent 技能使用

支持 [SKILL.md](SKILL.md) 的助手可以直接加载整个仓库。下面以用户级技能目录为例。已克隆仓库时，也可以将现有目录链接到技能目录，保留同级的 `scripts/`。

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/agent-relay.git "$HOME/.agents/skills/agent-relay"
~~~

> 用两个助手复核下方公开代码，比较证据并列出分歧，不启用工作区访问。

## 测试与反馈

~~~sh
python3 scripts/test_delegate.py
~~~

[提交问题](https://github.com/GitZhangChi/agent-relay/issues/new)时请附上操作系统、Python 版本和CLI 版本和错误阶段，避免粘贴原始额度报告。请先移除隐私信息。

如果这个工具帮你解决了问题，欢迎给项目点个 Star。 · [MIT](LICENSE) © GitZhangChi
