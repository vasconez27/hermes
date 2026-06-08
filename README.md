# THE AGENT THAT GROWS WITH YOU.

**Open Source · MIT License**

Not a coding copilot tethered to an IDE or a chatbot wrapper around a single API.
An autonomous agent that lives on your server, remembers what it learns,
and gets more capable the longer it runs.

---

## Install

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/vasconez27/hermes/main/install.sh | bash
```

**Windows** — clone and install manually:

```powershell
git clone https://github.com/vasconez27/hermes
cd hermes
pip install -e .
```

---

## Configure

```bash
hermes setup
```

Enter your [Anthropic API key](https://console.anthropic.com/) when prompted.
Config is stored at `~/.hermes/config.json`.

You can also set it as an environment variable:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

### Interactive chat

```bash
hermes
```

### Single prompt

```bash
hermes run "Research the latest approaches to GRPO training and write a summary"
```

### Resume a session

```bash
hermes chat --session my-project
```

### Memory stats

```bash
hermes memory
hermes memory --sessions   # list recent sessions
```

---

## How it works

Hermes wraps Claude with three capabilities that persist between sessions:

| Capability | What it does |
|---|---|
| **Web search** | Searches DuckDuckGo for current information on demand |
| **Memory** | Stores facts, search results, and conversation history in a local SQLite DB (`~/.hermes/memory.db`) |
| **Self-recall** | Looks up past knowledge before repeating work |

The agent decides autonomously when to search, when to remember, and when to use cached results.
The longer it runs, the richer its knowledge base — meaning fewer redundant searches and faster, more accurate answers.

---

## See it in action

```
> Research the latest approaches to GRPO training and write a summary

  web_search: 'GRPO training latest approaches 2025'
  web_search: 'GRPO vs PPO reinforcement learning LLMs'
  remember: 'grpo_overview'

GRPO (Group Relative Policy Optimization) has emerged as a memory-efficient
alternative to PPO for RLHF...
```

---

## Requirements

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

---

## Project structure

```
hermes/
├── hermes/
│   ├── agent.py        # Agent loop + tool dispatch
│   ├── cli.py          # CLI entry points
│   ├── config.py       # Config management (~/.hermes/config.json)
│   ├── memory.py       # Persistent memory (SQLite)
│   └── tools/
│       └── web_search.py
├── install.sh
├── pyproject.toml
└── LICENSE
```

---

## License

MIT — see [LICENSE](LICENSE).
