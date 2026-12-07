import json
from http.server import BaseHTTPRequestHandler, HTTPServer


def _text(content: str) -> dict:
    return {"model": "dexter-1", "content": content, "role": "assistant", "finish_reason": None}


def _stop(tokens: int) -> dict:
    return {
        "model": "dexter-1",
        "content": None,
        "role": "assistant",
        "finish_reason": "stop",
        "usage": {"completion_tokens": tokens},
    }


def _tools(*calls: tuple[str, list[str]]) -> dict:
    return {
        "model": "dexter-1",
        "content": "",
        "role": "assistant",
        "tool_calls": [{"tool_name": name, "arguments": arguments} for name, arguments in calls],
        "finish_reason": "tool",
    }


RESPONSES = {
    "hello": [_text("Hello! "), _text("I'm Dexter's agent."), _stop(8)],
    "skill": [
        _text("Let me load the greeting skill."),
        _tools(("read_skill", ["greeting"])),
        _stop(10),
    ],
    # Tools in one batch run in parallel, so the write and the read are separate batches.
    "memory": [
        _text("Let me remember that."),
        _tools(("write_memory", ["name", "Dexter", "Lab"])),
        _tools(("read_memory", ["name"])),
        _stop(14),
    ],
    "tools": [
        _text("Running a few tools."),
        _tools(
            ("add", ["2", "7"]),
            ("write_file", ["output.txt", "Hello from Dexter"]),
            ("concat", ["Dex", "ter"]),
        ),
        _stop(16),
    ],
    # Three 1s waits in one batch finish in ~1s, because tools run in parallel.
    "wait": [
        _text("Waiting a bit."),
        _tools(("wait", ["1"]), ("wait", ["1"]), ("wait", ["1"])),
        _stop(6),
    ],
    "files": [
        _text("Let me look around."),
        _tools(("list_files", ["."])),
        _stop(8),
    ],
    "time": [
        _text("Checking the clock."),
        _tools(("current_time", [])),
        _stop(6),
    ],
}
DEFAULT_RESPONSE = [_text("Sorry, I don't understand."), _stop(5)]


class ChatHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/chat":
            self._send(404, {"error": "not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            user_message = json.loads(self.rfile.read(length))
            content, role = user_message["content"], user_message["role"]
        except (ValueError, KeyError, TypeError):
            self._send(400, {"error": "body must be JSON with 'content' and 'role' fields"})
            return

        if not isinstance(content, str) or role != "user":
            self._send(400, {"error": "'content' must be a string and 'role' must be 'user'"})
            return

        self._send(200, RESPONSES.get(content.strip().lower(), DEFAULT_RESPONSE))

    def _send(self, status: int, body: dict | list) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    HTTPServer(("localhost", 8000), ChatHandler).serve_forever()
