# StackScout

An AI-powered research assistant for exploring and comparing open-source software libraries from the terminal.

StackScout combines live GitHub and PyPI metadata with conversational LLM responses to help developers make informed library adoption decisions. It is built with Python, asynchronous HTTP clients, Pydantic and OpenRouter, without an agent framework.

## Features

- Research public repositories, package versions, licensing and declared dependencies.
- Compare library popularity, recent development activity and Python compatibility.
- Stream assistant responses with Markdown rendering in the terminal.
- Maintain conversation context for follow-up questions.
- Handle external API failures, timeouts and rate limits with bounded resource usage.

## Architecture

```mermaid
flowchart TD
    CLI[Rich CLI] --> O[Orchestrator]
    O <--> L[OpenRouter client]
    O --> A[Stream accumulator]
    O --> C[Conversation history]
    O --> T[Read-only tool layer]
    T --> G[GitHub client]
    T --> P[PyPI client]
    G --> GH[GitHub REST API]
    P --> PY[PyPI JSON API]
```

The application separates presentation, conversation state, model communication and external API access. Pydantic models validate inputs and normalize responses. The tool registry, executor and dispatcher are separate components, while the shared asynchronous HTTP client manages connections and request lifecycle.

## Getting started

### Prerequisites

- Python 3.13 or later
- [uv](https://docs.astral.sh/uv/)
- An OpenRouter API key and a model that supports streaming and tool calling
- A GitHub token (optional, recommended for authenticated API access)

### Installation

From the cloned `stackscout-ai` repository:

```bash
uv sync --locked
cp .env.example .env
```

Edit `.env` locally and set the following values. Never commit real credentials.

```dotenv
OPENROUTER_API_KEY=
OPENROUTER_LLM_MODEL=
GITHUB_TOKEN=
```

Set `OPENROUTER_LLM_MODEL` to a supported model identifier from your OpenRouter account. The GitHub token should have only the permissions necessary for public metadata access.

> The current application reads `OPENROUTER_LLM_MODEL`, not `OPENROUTER_MODEL`. Use the former in your local configuration.

### Run

```bash
uv run stackscout-ai
```

Enter a question at the prompt. Use `/reset` to clear conversation history, or Ctrl+C to exit.

## Example questions

- Compare HTTPX and Requests for asynchronous Python applications.
- Which Python versions does FastAPI support?
- Summarize the recent releases of Pydantic.
- Compare Flask and Django based on maintenance activity and declared dependencies.
- What is the latest published version of HTTPX?

Ask follow-up questions to explore the results. Library recommendations should be evaluated against your application's requirements rather than popularity alone.

## Configuration

| Variable | Default | Purpose |
|---|---:|---|
| `OPENROUTER_API_KEY` | Required | OpenRouter authentication |
| `OPENROUTER_LLM_MODEL` | Required | Model identifier |
| `GITHUB_TOKEN` | Optional | GitHub authentication |
| `GITHUB_TIMEOUT_SECONDS` | 10 | GitHub request timeout |
| `INTERACTION_TIMEOUT_SECONDS` | 120 | Deadline for one interaction |
| `MAX_USER_INPUT_CHARS` | 4,000 | User input length limit |
| `MAX_LLM_OUTPUT_TOKENS` | 4,096 | Output token limit per inference |
| `MAX_TOOL_RESULT_ITEMS` | 20 | Maximum returned items |
| `MAX_TOOL_RESULT_BYTES` | 65,536 | Serialized tool result size limit |
| `MAX_EXTERNAL_DESCRIPTION_CHARS` | 2,000 | Limit on selected external text fields |
| `MAX_CONVERSATION_TURNS` | 20 | Maximum user turns before reset |

The OpenRouter client and PyPI client currently use constructor-level timeout settings. `OPENROUTER_TIMEOUT_SECONDS` in the example environment file is not yet consumed by the application.

## Resilience and safeguards

- Reusable asynchronous HTTP connections and configurable pool limits.
- Bounded retry policy for transient metadata request failures; streaming inference is not automatically replayed.
- Provider-specific rate-limit errors and waiting-period notices.
- Per-interaction deadline and tool-call budget.
- Strict input validation and bounded serialized results.
- Stream cleanup and conversation rollback on interrupted interactions.
- Explicitly registered read-only capabilities.

These measures reduce operational risk, but do not constitute a security certification or guarantee of production readiness. External content remains untrusted; source metadata and model recommendations should be verified before use.

## Technology stack

| Component | Technology |
|---|---|
| Runtime | Python 3.13+ |
| Dependency management | uv |
| HTTP integration | HTTPX / asyncio |
| Validation | Pydantic |
| LLM | OpenRouter |
| Terminal UI | Rich |

## Current limitations

- CLI only; no hosted multi-user service, REST interface or MCP server.
- Python package metadata only; npm and Maven are not supported yet.
- Conversation state is in memory and is not persisted across sessions.
- Results may be incomplete or truncated, and upstream data may be stale or temporarily unavailable.
- No comprehensive automated regression suite or full dependency security audit.
- Detailed structured logging, aggregate token accounting and observability remain future work. The current CLI displays overall latency and the final inference's reported token usage, not cumulative usage across every inference.

## Roadmap

- npm and Maven Central package metadata support.
- Optional REST and web interfaces, caching and persistent conversations.
- Optional MCP integration for read-only package metadata.

## Acknowledgments

StackScout is an AI engineering learning project built on [GitHub](https://github.com), [PyPI](https://pypi.org) and [OpenRouter](https://openrouter.ai).
