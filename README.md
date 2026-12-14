# Fellows MCP Application Opener

## Requirements
- Python 3.10+
- The official Fellows MCP server URL
- Your application unlock code

## Install and run (Windows)
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

## How to use
1. Paste the official Fellows MCP Streamable HTTP URL.
2. Click **Connect and discover tools**.
3. Inspect the discovered tool names and input schemas in the log.
4. Select the tool documented by Fellows as the application unlock/open tool.
5. Enter your unlock code. Confirm the JSON argument keys match the displayed schema.
6. Click **Submit unlock code** and read the server response.

## Important
The original instructions do not identify the Fellows server URL, transport, tool name,
or input schema. This app uses MCP Streamable HTTP and discovers the server's tools.
If Fellows uses stdio, SSE, OAuth, or a custom tool schema, the connection code must
be adjusted to match its official instructions. Do not enter your unlock code into an
untrusted server URL. The app does not store the code.
