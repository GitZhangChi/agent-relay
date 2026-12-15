# Agent Relay

**English** · [简体中文](README.zh-CN.md)

**Ask Grok and Antigravity to review the same snippet independently, or give each a different question.** This macOS CLI checks quota before dispatch, runs the selected providers in parallel and returns JSON with a summary, evidence and open questions for each reviewer.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/delegate.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

| Target | Standard input | Use case |
| --- | --- | --- |
| `grok` / `agy` | Plain text | One reviewer |
| `both` | Plain text | Two independent reads of the same input |
| `split` | JSON with string keys and values for `grok` and `agy` | Separate questions, one report per provider |

## Quick start

Use Python 3.10+ and Bash or Zsh. The Python scripts use only the standard library.

~~~sh
git clone https://github.com/GitZhangChi/agent-relay.git
cd agent-relay
~~~

Start offline. The tests mock provider calls. The second command intentionally omits one task to show how the CLI rejects an incomplete split before contacting either provider.

~~~sh
python3 scripts/test_delegate.py
printf '%s' '{"grok":"Review the condition"}' | python3 scripts/delegate.py split
~~~

~~~json
{"status": "takeover", "error": "expected_grok_and_agy"}
~~~

This example exits with code 2. To run a real review, check the prerequisites below.

## Before the first live review

Sign in to the selected CLIs on macOS. Check that their model IDs match `MODELS` in [delegate.py](scripts/delegate.py) and that each CLI supports `usage --json`. Both examples below send text to external providers and can consume quota. Use only material you are allowed to share.

- **Grok** · The adapter expects a weekly Premium usage report and zero pay-as-you-go cents used.
- **Antigravity** · The adapter checks Gemini weekly and five-hour buckets. A configured custom model provider blocks the request.
- **Reserve** · A provider is skipped if any checked window has less than 15% remaining. This preflight cannot guarantee final cost.

~~~sh
printf '%s' 'Review this Python condition: x > 0 and x < 0' | python3 scripts/delegate.py both
printf '%s' '{"grok":"Explain HTTP 304","agy":"Explain HTTP 204"}' | python3 scripts/delegate.py split
~~~

## Read the result

A dispatched request returns an array of provider reports. Check each `status` independently. The prompt asks for Chinese answers. Here is an illustrative `result` object for the first example.

~~~json
{
  "summary": "对于普通整数，这个条件恒为假。",
  "evidence": ["同一个整数无法同时大于零且小于零。"],
  "unknowns": ["需要确认业务是否希望排除零。"]
}
~~~

| Exit | What to do |
| --- | --- |
| `0` | Read each result and any warnings. |
| `1` | At least one provider needs attention. Keep successful responses and inspect the error phase. |
| `2` | Check arguments, JSON keys and the 96 KiB input limit. |

## Workspace access and privacy

Text review is the default. Use `--workspace DIR` only with a single provider and explicit permission to modify that directory. The working directory alone cannot enforce isolation. If `verify_before_retry` appears, inspect the diff before retrying.

The relay writes metrics to `~/.local/state/agent-relay/usage.jsonl` and excludes the result body. The input filter is heuristic. Keep credentials and confidential material out of prompts.

## Use as an agent skill

For agents that read [SKILL.md](SKILL.md), install the whole repository. This example uses the user skills directory. If you already cloned the project, you can link that folder instead. Keep `scripts/` alongside the skill.

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/agent-relay.git "$HOME/.agents/skills/agent-relay"
~~~

> Use both reviewers on the public snippet below. Compare their evidence and list disagreements. Do not enable workspace access.

## Tests and feedback

~~~sh
python3 scripts/test_delegate.py
~~~

[Open an issue](https://github.com/GitZhangChi/agent-relay/issues/new) with your OS, Python version and CLI versions and the error phase, without raw usage reports. Remove private data first.

If this saved you time, a GitHub star helps others find the project. · [MIT](LICENSE) © GitZhangChi
