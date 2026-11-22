# ⚡ OpenYantra Transparent Memory Gateway (`yantra proxy`)

**Target Audience:** Developers using Cursor, Claude Code, Cline, Aider, Windsurf, or custom LLM scripts.  
**Version:** v6.3.0 ("Prana")  
**Endpoint:** `http://127.0.0.1:7332/v1`  

---

## 1. Overview & Architecture

Autonomous agents and LLMs suffer from **agent amnesia** because traditional memory systems require models to explicitly invoke memory search tools or require humans to manually copy-paste prompt context.

The **OpenYantra Transparent Memory Gateway** solves this by acting as a zero-latency local reverse proxy between your editor/IDE and your upstream LLM provider:

```mermaid
flowchart LR
    IDE["AI Editor / Client\n(Cursor / Claude Code / Cline / Aider)"]
    -->|"POST /v1/chat/completions"| Proxy["⚡ OpenYantra Gateway\n(:7332)"]
    
    Proxy -->|"1. Sub-5ms Centroid Routing"| VK["VidyaKosha / Sutra\n(Prunes Irrelevant Sheets)"]
    VK -->|"2. Return Top Context"| Proxy
    Proxy -->|"3. Inject <yantra_memory> into System Prompt"| Upstream["Upstream LLM\n(OpenAI / Anthropic / Ollama / Apple FM)"]
    
    Upstream -->|"4. Stream Response"| Proxy
    Proxy -->|"5. Stream Response Directly"| IDE
    Proxy -.->|"6. Async Harvest Decisions"| WAL["Chitrapat / SQLite WAL\n(Session Log)"]
```

### Core Benefits:
* **Zero User Friction:** Point your editor's base URL to `http://127.0.0.1:7332/v1` once. No MCP configuration required.
* **Zero Model Blindness:** Context is injected *Just-In-Time* directly into the system prompt; the model doesn't need to remember to call tools.
* **Zero User Latency:** Memory centroid routing completes in $< 3\text{ms}$. Streamed tokens pass through directly without buffering.
* **Passive Harvesting:** As you converse, OpenYantra automatically detects architectural choices and logs them into your memory ledger.

---

## 2. Quickstart (60 Seconds)

### Step 1: Start the Gateway
```bash
yantra proxy
```
*By default, the gateway binds to `http://127.0.0.1:7332/v1` and proxies upstream requests to `https://api.openai.com/v1` (or local Ollama if active).*

---

### Step 2: Configure Your Favorite AI Client

#### 1. Cursor IDE
1. Open **Cursor Settings** (`Cmd+,` or `Ctrl+,`) $\to$ **Features** $\to$ **Model**.
2. Under **OpenAI API Key**, configure:
   * **OpenAI Base URL:** `http://127.0.0.1:7332/v1`
   * **API Key:** Any string (e.g., `yantra` or your real upstream API key)
3. Select any standard model (`gpt-4o`, `claude-3-5-sonnet`, etc.).

---

#### 2. Claude Code CLI
Run Claude Code with the custom OpenAI-compatible endpoint:
```bash
export OPENAI_BASE_URL="http://127.0.0.1:7332/v1"
export OPENAI_API_KEY="yantra"
claude
```

---

#### 3. Cline (VS Code Extension)
1. Open Cline extension settings.
2. Select **API Provider:** `OpenAI Compatible`.
3. Set **Base URL:** `http://127.0.0.1:7332/v1`.
4. Set **API Key:** `yantra` (or your upstream provider key).

---

#### 4. Aider CLI
```bash
aider --openai-api-base http://127.0.0.1:7332/v1 --openai-api-key yantra
```

---

#### 5. Python (OpenAI SDK)
```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:7332/v1",
    api_key="yantra"  # or your actual upstream key if forwarded
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "What is our database strategy?"}]
)
print(response.choices[0].message.content)
```

---

## 3. CLI Options & Environment Variables

| Flag | Env Variable | Default | Description |
| :--- | :--- | :---: | :--- |
| `--port`, `-p` | `OPENYANTRA_GATEWAY_PORT` | `7332` | Local port for gateway server |
| `--host` | `OPENYANTRA_GATEWAY_HOST` | `127.0.0.1` | Local host IP binding |
| `--upstream`, `-u` | `OPENYANTRA_UPSTREAM_URL` | `https://api.openai.com/v1` | Upstream LLM provider base URL |
| `--budget`, `-b` | `OPENYANTRA_GATEWAY_BUDGET` | `512` | Token budget ceiling for injected memory context |
| `--no-harvest` | `OPENYANTRA_GATEWAY_NO_HARVEST` | `False` | Disable passive turn harvesting |

### Example: Proxying to Local Ollama
```bash
yantra proxy --upstream http://localhost:11434/v1
```

### Example: Proxying to Anthropic / OpenRouter
```bash
yantra proxy --upstream https://openrouter.ai/api/v1
```

---

## 4. Advanced Request Headers

You can control OpenYantra Gateway per-request via HTTP headers:

* **`X-Yantra-Bypass: true`**: Completely bypasses memory injection for that request (pure passthrough).
* **`X-Yantra-Budget: 1024`**: Dynamically overrides the memory token budget for large reasoning contexts.
* **`X-Project-Scope: MyProject`**: Overrides the detected workspace project to scope memory retrieval.
