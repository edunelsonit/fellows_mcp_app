"""
Fellows MCP Application Opener
- Connects to an MCP server using Streamable HTTP.
- Lists available tools.
- Lets you select the tool that accepts your application unlock code.
- Calls the selected tool and displays the response.

Install:
    py -m pip install -r requirements.txt
Run:
    py app.py

Important:
The Fellows server's exact tool name and input schema are not known from the
three-step instructions alone. This app discovers the tools and lets you
supply the correct tool and arguments rather than guessing an endpoint.
"""
import asyncio
import json
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import urlparse

try:
    from mcp import ClientSession
    try:
        from mcp.client.streamable_http import streamable_http_client
    except ImportError:
        from mcp.client.streamable_http import streamablehttp_client as streamable_http_client
except ImportError as exc:
    ClientSession = None
    streamable_http_client = None
    MCP_IMPORT_ERROR = exc
else:
    MCP_IMPORT_ERROR = None


def format_exception(exc):
    lines = [f"{type(exc).__name__}: {exc}"]
    nested = getattr(exc, "exceptions", ())
    for index, child in enumerate(nested, start=1):
        child_lines = format_exception(child).splitlines()
        lines.append(f"  {index}. {child_lines[0]}")
        lines.extend(f"     {line}" for line in child_lines[1:])
    return "\n".join(lines)


class FellowsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Fellows Application Opener")
        self.root.geometry("760x650")
        self.root.minsize(650, 560)
        self.tools = []
        self.connected = False
        self._build()

    def _build(self):
        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="Fellows Application Opener",
                  font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(main, text="Connect to the Fellows MCP server and submit your unlock code.",
                  foreground="#555").pack(anchor="w", pady=(3, 16))

        server_frame = ttk.LabelFrame(main, text="1. MCP server connection", padding=12)
        server_frame.pack(fill="x", pady=5)
        ttk.Label(server_frame, text="Server URL").grid(row=0, column=0, sticky="w")
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(server_frame, textvariable=self.url_var)
        self.url_entry.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.connect_btn = ttk.Button(server_frame, text="Connect and discover tools",
                                      command=self.connect)
        self.connect_btn.grid(row=1, column=1, padx=(10, 0), pady=(4, 8))
        server_frame.columnconfigure(0, weight=1)

        self.connection_status = ttk.Label(server_frame, text="Not connected")
        self.connection_status.grid(row=2, column=0, columnspan=2, sticky="w")

        submit_frame = ttk.LabelFrame(main, text="2. Submit application unlock code", padding=12)
        submit_frame.pack(fill="x", pady=8)
        ttk.Label(submit_frame, text="Available server tool").grid(row=0, column=0, sticky="w")
        self.tool_var = tk.StringVar()
        self.tool_combo = ttk.Combobox(submit_frame, textvariable=self.tool_var,
                                       state="readonly")
        self.tool_combo.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        ttk.Label(submit_frame, text="Unlock code").grid(row=2, column=0, sticky="w")
        self.code_var = tk.StringVar()
        self.code_entry = ttk.Entry(submit_frame, textvariable=self.code_var, show="•")
        self.code_entry.grid(row=3, column=0, sticky="ew", pady=(4, 8))
        ttk.Label(submit_frame, text="Tool arguments (JSON) — edit to match the tool schema").grid(
            row=4, column=0, sticky="w")
        self.args_text = tk.Text(submit_frame, height=5, wrap="word")
        self.args_text.grid(row=5, column=0, sticky="ew", pady=(4, 8))
        self.args_text.insert("1.0", '{\\n  "unlock_code": "YOUR_CODE"\\n}')
        self.tool_combo.bind("<<ComboboxSelected>>", self.on_tool_selected)
        self.submit_btn = ttk.Button(submit_frame, text="Submit unlock code",
                                      command=self.submit_code, state="disabled")
        self.submit_btn.grid(row=6, column=0, sticky="w")
        submit_frame.columnconfigure(0, weight=1)

        wait_frame = ttk.LabelFrame(main, text="3. Application response", padding=12)
        wait_frame.pack(fill="both", expand=True, pady=5)
        self.progress = ttk.Progressbar(wait_frame, mode="indeterminate")
        self.progress.pack(fill="x", pady=(0, 8))
        self.log = tk.Text(wait_frame, height=10, wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True)

        ttk.Label(main, text="Security: use only the official Fellows MCP URL. Your code is not saved by this app.",
                  foreground="#8a4b08", wraplength=700).pack(anchor="w", pady=(10, 0))

    def write_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def ui(self, callback, *args):
        self.root.after(0, lambda: callback(*args))

    def connect(self):
        if ClientSession is None:
            messagebox.showerror("Missing dependency",
                "Install dependencies first:\\npy -m pip install -r requirements.txt")
            return
        url = self.url_var.get().strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            messagebox.showwarning("Invalid URL", "Enter the full official MCP URL (https://...).")
            return
        self.connect_btn.configure(state="disabled")
        self.progress.start(10)
        self.connection_status.configure(text="Connecting…")
        self.write_log("Connecting to MCP server…")
        threading.Thread(target=self._connect_worker, args=(url,), daemon=True).start()

    def _connect_worker(self, url):
        try:
            async def work():
                async with streamable_http_client(url) as streams:
                    read_stream, write_stream = streams[:2]
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        result = await session.list_tools()
                        return [{"name": t.name, "description": t.description or "",
                                 "inputSchema": t.input_schema} for t in result.tools]
            tools = asyncio.run(work())
            self.ui(self._connected, tools)
        except Exception as exc:
            self.ui(self._connection_failed, format_exception(exc))

    def _connected(self, tools):
        self.progress.stop()
        self.connect_btn.configure(state="normal")
        self.tools = tools
        self.connected = True
        names = [t["name"] for t in tools]
        self.tool_combo["values"] = names
        if names:
            self.tool_combo.current(0)
            self.on_tool_selected()
            self.submit_btn.configure(state="normal")
            self.connection_status.configure(text=f"Connected — {len(names)} tool(s) discovered")
            self.write_log("Connection successful. Discovered tools:")
            for t in tools:
                self.write_log(f"• {t['name']}: {t['description']}")
            self.write_log("Select the tool that unlocks/opens your application.")
        else:
            self.connection_status.configure(text="Connected, but no tools were advertised.")
            self.write_log("No tools were returned by the server.")

    def _connection_failed(self, error):
        self.progress.stop()
        self.connect_btn.configure(state="normal")
        self.connection_status.configure(text="Connection failed")
        self.write_log("Connection error: " + error)
        messagebox.showerror("MCP connection failed", error)

    def on_tool_selected(self, _event=None):
        name = self.tool_var.get()
        tool = next((t for t in self.tools if t["name"] == name), None)
        if not tool:
            return
        schema = tool.get("inputSchema", {})
        props = schema.get("properties", {})
        # Suggest a JSON argument object based on the server's advertised schema.
        suggested = {}
        for key, spec in props.items():
            if "unlock" in key.lower() or "code" in key.lower():
                suggested[key] = self.code_var.get() or "YOUR_CODE"
            elif "string" == spec.get("type"):
                suggested[key] = ""
            elif spec.get("type") == "boolean":
                suggested[key] = False
            elif spec.get("type") in ("integer", "number"):
                suggested[key] = 0
            elif spec.get("type") == "array":
                suggested[key] = []
            elif spec.get("type") == "object":
                suggested[key] = {}
        self.args_text.delete("1.0", "end")
        self.args_text.insert("1.0", json.dumps(suggested, indent=2))
        self.write_log(f"Selected tool: {name}")
        self.write_log("Input schema: " + json.dumps(schema, indent=2))

    def submit_code(self):
        if not self.connected:
            return
        name = self.tool_var.get()
        code = self.code_var.get().strip()
        if not name:
            messagebox.showwarning("Choose a tool", "Select the correct application-unlock tool.")
            return
        if not code:
            messagebox.showwarning("Missing code", "Enter your application unlock code.")
            return
        try:
            arguments = json.loads(self.args_text.get("1.0", "end").strip() or "{}")
        except json.JSONDecodeError as exc:
            messagebox.showerror("Invalid JSON", str(exc))
            return
        if not isinstance(arguments, dict):
            messagebox.showerror("Invalid arguments", "Tool arguments must be a JSON object.")
            return

        # Replace common code placeholders with the entered code.
        for key, value in list(arguments.items()):
            if isinstance(value, str) and value in ("YOUR_CODE", "YOUR_UNLOCK_CODE"):
                arguments[key] = code
        # Fill any obvious code field if it was left blank.
        for key in arguments:
            if ("unlock" in key.lower() or "code" in key.lower()) and not arguments[key]:
                arguments[key] = code

        self.submit_btn.configure(state="disabled")
        self.progress.start(10)
        self.write_log(f"Submitting to tool '{name}'…")

        url = self.url_var.get().strip()
        threading.Thread(target=self._submit_worker,
                         args=(url, name, arguments), daemon=True).start()

    def _submit_worker(self, url, name, arguments):
        try:
            async def work():
                async with streamable_http_client(url) as streams:
                    read_stream, write_stream = streams[:2]
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        result = await session.call_tool(name, arguments=arguments)
                        return result
            result = asyncio.run(work())
            payload = {
                "isError": getattr(result, "isError", False),
                "content": [
                    {"type": getattr(c, "type", "text"),
                     "text": getattr(c, "text", str(c))}
                    for c in getattr(result, "content", [])
                ],
                "structuredContent": getattr(result, "structuredContent", None)
            }
            self.ui(self._submission_done, payload)
        except Exception as exc:
            self.ui(self._submission_failed, format_exception(exc))

    def _submission_done(self, payload):
        self.progress.stop()
        self.submit_btn.configure(state="normal")
        self.write_log("Server response:")
        self.write_log(json.dumps(payload, indent=2, default=str))
        if payload.get("isError"):
            self.write_log("The server reported an error. Check the tool and its required arguments.")
        else:
            self.write_log("Request completed. Check the response above for the application's status or URL.")
            # If the server returns a URL, display it; opening is left to the user.
            text_blob = json.dumps(payload)
            import re
            urls = re.findall(r'https?://[^\\s"\\\\]+', text_blob)
            if urls:
                self.write_log("URL(s) returned by server: " + ", ".join(urls))

    def _submission_failed(self, error):
        self.progress.stop()
        self.submit_btn.configure(state="normal")
        self.write_log("Submission error: " + error)
        messagebox.showerror("Submission failed", error)


if __name__ == "__main__":
    if MCP_IMPORT_ERROR is not None:
        preflight_root = tk.Tk()
        preflight_root.withdraw()
        messagebox.showerror(
            "Missing dependency",
            "The MCP package is not installed for the Python interpreter running this app.\n\n"
            f"Current interpreter:\n{sys.executable}\n\n"
            "Fix it in this project:\n"
            "py -m venv venv\n"
            ".\\venv\\Scripts\\Activate.ps1\n"
            "python -m pip install -r requirements.txt\n"
            "python app.py",
        )
        preflight_root.destroy()
        raise SystemExit(1)

    root = tk.Tk()
    app = FellowsApp(root)
    root.mainloop()
