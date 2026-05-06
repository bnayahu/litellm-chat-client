# LiteLLM Chat Client

A lightweight web-based chat client for interacting with multiple LLMs via a LiteLLM proxy.

## Features

- 🚀 **Lightweight**: Built with Streamlit for fast, simple deployment
- 🔄 **Multi-Model Support**: Switch between different LLM models seamlessly
- 📎 **File Attachments**: Attach text files, code, and documents to your prompts
- 📝 **Persistent History**: All conversations logged in JSONL format
- 🎯 **Dynamic Model Discovery**: Automatically queries LiteLLM proxy for available models
- ⚙️ **Easy Configuration**: Simple `.env` and YAML configuration

## Prerequisites

- Python 3.9 or higher
- [uv](https://github.com/astral-sh/uv) - Fast Python package installer
- A running LiteLLM proxy instance

## Installation

1. **Clone or download this repository**

2. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Set up the project**:
   ```bash
   # Create virtual environment and install dependencies
   make install
   ```

   Or manually:
   ```bash
   uv venv
   uv pip install streamlit openai python-dotenv pyyaml
   ```

4. **Configure environment variables**:
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env with your credentials
   nano .env  # or use your preferred editor
   ```

   Set the following variables in `.env`:
   ```env
   OPENAI_API_KEY=your_api_key_here
   OPENAI_API_BASE=http://localhost:4000
   ```

5. **Configure models** (optional):
   
   Edit `config.yaml` to customize the fallback model list. This is used if the LiteLLM proxy cannot be queried for available models.

## Usage

### Quick Start

Run the application using the Makefile:

```bash
make run
```

Or manually:

```bash
uv run streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`.

### Using the Chat Client

1. **Select a Model**: Choose from the dropdown in the sidebar
2. **Attach Files** (optional): Click "Browse files" to attach text files, code, or documents
3. **Start Chatting**: Type your message in the input box at the bottom
4. **New Session**: Click "🔄 New Session" to start fresh
5. **Switch Models**: Selecting a different model automatically creates a new session

### File Attachments

The chat client supports attaching files to your prompts:

- **Supported formats**: Text files (`.txt`, `.md`), code files (`.py`, `.js`, `.html`, `.css`, `.json`, `.yaml`, etc.)
- **Multiple files**: Attach multiple files at once
- **Automatic processing**: File contents are automatically included in your prompt
- **Logged**: Attachment metadata is saved in chat history

**Example use cases:**
- Attach code files for debugging or review
- Include configuration files for context
- Share documentation or specifications
- Provide data files for analysis

### Chat History

All conversations are automatically saved to the `logs/` directory in JSONL format:

- **Filename pattern**: `chat_YYYYMMDD_HHMMSS_<model_name>.jsonl`
- **New file created**: When starting a new session or switching models
- **Format**: Each line is a JSON object with:
  ```json
  {
    "timestamp": "2024-01-01T12:00:00.000000",
    "role": "user|assistant",
    "content": "message content",
    "model": "model-identifier",
    "session_id": "20240101_120000",
    "attachments": [
      {
        "name": "example.py",
        "type": "text/x-python",
        "size": 1234
      }
    ]
  }
  ```
  
  Note: The `attachments` field is only present when files are attached to a message.

## Configuration

### Environment Variables (`.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | API key for authentication | `sk-...` |
| `OPENAI_API_BASE` | LiteLLM proxy base URL | `http://localhost:4000` |

### Model Configuration (`config.yaml`)

```yaml
# Fallback model list (used if proxy query fails)
models:
  - id: gpt-4
    name: GPT-4
  - id: gpt-3.5-turbo
    name: GPT-3.5 Turbo

# Default model selection
default_model: gpt-3.5-turbo

# Streamlit server configuration
server:
  port: 8501  # Port for the Streamlit application
```

**Server Configuration:**
- `port`: The port number on which the Streamlit application will run (default: 8501)
- Change this value if you need to run on a different port
- The `make run` command automatically reads this configuration

## Project Structure

```
chat-client/
├── app.py                 # Main Streamlit application
├── config.yaml            # Model configuration
├── pyproject.toml         # Python dependencies
├── Makefile               # Build automation
├── .env                   # Environment variables (create from .env.example)
├── .env.example           # Example environment file
├── .gitignore             # Git ignore rules
├── logs/                  # Chat history logs (auto-created)
├── DESIGN.md              # Design documentation
├── IMPLEMENTATION_PLAN.md # Implementation details
└── README.md              # This file
```

## Makefile Targets

| Target | Description |
|--------|-------------|
| `make help` | Show available targets |
| `make install` | Install dependencies using uv |
| `make run` | Run the Streamlit application |
| `make clean` | Remove virtual environment and cache files |

## Troubleshooting

### "Missing configuration" error

Make sure you've created a `.env` file with valid `OPENAI_API_KEY` and `OPENAI_API_BASE` values.

### "No models available" error

1. Check that your LiteLLM proxy is running and accessible
2. Verify the `OPENAI_API_BASE` URL in `.env`
3. Ensure `config.yaml` has a valid model list as fallback

### Import errors

Run `make install` or `uv pip install -e .` to install dependencies.

### Port already in use

If the configured port is already in use, you can either:
1. Change the `server.port` value in `config.yaml` to a different port
2. Streamlit will automatically try the next available port if the configured one is busy

Check the terminal output for the actual URL.

## Development

### Adding New Models

Edit `config.yaml` and add your model to the list:

```yaml
models:
  - id: your-model-id
    name: Your Model Display Name
```

### Customizing the UI

The Streamlit interface can be customized by editing `app.py`. Key sections:

- **Page config**: Line ~100 (`st.set_page_config`)
- **Sidebar**: Lines ~130-180
- **Main chat**: Lines ~185+

## License

This project is provided as-is for use with LiteLLM proxy instances.

## Contributing

Feel free to submit issues and enhancement requests!