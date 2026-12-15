# agent-relay

Send scoped tasks to Grok and Antigravity CLIs with quota checks and structured results.

把一段文本交给两个 CLI 独立复核，或通过 split 分发不同任务。返回中文结论、证据和未确认项。

## Quick start · 快速开始

Python 3.10+ · Standard library only

~~~sh
git clone https://github.com/GitZhangChi/agent-relay.git
cd agent-relay
printf '%s' 'Review this condition: x > 0 and x < 0' | python3 scripts/delegate.py both
printf '%s' '{"grok":"Explain HTTP 304","agy":"Explain HTTP 204"}' | python3 scripts/delegate.py split
~~~

Requires signed-in grok or agy on macOS. Check MODELS in scripts/delegate.py against your CLI versions. Inputs go to external providers and may consume quota. Never send secrets. The 15% reserve check depends on CLI quota formats. Local metrics go to ~/.local/state/agent-relay/usage.jsonl.

默认只处理文本。仅在明确授权时使用单个提供方加 --workspace DIR，该模式可修改文件，目录参数不构成安全隔离。失败后先检查改动再重试。

## Agent skill · 安装

Clone this repository into your agent's skills directory under the name **agent-relay**. The entry point is [SKILL.md](SKILL.md). Keep the scripts directory beside it.

也可以直接使用命令行。以下离线测试无需账号或网络。

~~~sh
python3 scripts/test_delegate.py
~~~

[MIT](LICENSE) © GitZhangChi
