---
name: agent-relay
description: "Send scoped tasks to Grok and Antigravity CLIs with quota checks and structured results. 把一段文本交给两个 CLI 独立复核，或通过 split 分发不同任务。返回中文结论、证据和未确认项。"
---

# agent-relay

Run from the skill directory. Replace sample arguments with user-provided paths or inputs. Resolve relative input paths before changing directories. Ask before overwriting existing files or sharing data externally.

~~~sh
printf '%s' 'Review this condition: x > 0 and x < 0' | python3 scripts/delegate.py both
printf '%s' '{"grok":"Explain HTTP 304","agy":"Explain HTTP 204"}' | python3 scripts/delegate.py split
~~~

Requires signed-in grok or agy on macOS. Check MODELS in scripts/delegate.py against your CLI versions. Inputs go to external providers and may consume quota. Never send secrets. The 15% reserve check depends on CLI quota formats. Local metrics go to ~/.local/state/agent-relay/usage.jsonl.

默认只处理文本。仅在明确授权时使用单个提供方加 --workspace DIR，该模式可修改文件，目录参数不构成安全隔离。失败后先检查改动再重试。

Report the result, any output path and limitations. Do not claim success when a command fails.
