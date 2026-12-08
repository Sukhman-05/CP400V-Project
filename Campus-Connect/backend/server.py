import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import SubprocessError, run
from uuid import UUID, uuid4

CATEGORIES = {"Advising", "Enrollment", "IT Support"}
PASSWORD = Path(os.getenv("PGPASSWORD_FILE", "/run/secrets/app_password")).read_text().strip()
PG_ENV = {**os.environ, "PGPASSWORD": PASSWORD, "PGOPTIONS": "-c statement_timeout=2500"}
FIELDS = "id, category, subject, status, created_at"


def query(sql, **params):
    command = ["psql", "-X", "-A", "-t", "-q", "-v", "ON_ERROR_STOP=1"]
    for name, value in params.items():
        command.extend(["-v", f"{name}={value}"])
    result = run(command, input=sql, text=True, capture_output=True,
                 env=PG_ENV, timeout=5, check=True)
    return json.loads(result.stdout) if result.stdout.strip() else None


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(6)

    def log_request(self, code="-", size="-"):
        route = "/api/requests/:id" if self.path.startswith("/api/requests/") else "portal"
        self.log_message("%s %s %s", self.command, route, code)

    def reply(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        try:
            if self.path == "/ready":
                query("SELECT to_json(count(*)) FROM (SELECT id FROM requests LIMIT 1) sample;")
                self.reply(200, {"status": "ready"})
                return
            if not self.path.startswith("/api/requests/"):
                self.reply(404, {"error": "Route not found."})
                return
            try:
                request_id = str(UUID(self.path.rsplit("/", 1)[-1]))
            except ValueError:
                self.reply(400, {"error": "Enter a valid request ID."})
                return
            row = query(
                f"SELECT row_to_json(r) FROM (SELECT {FIELDS} FROM requests WHERE id = :'id') r;",
                id=request_id,
            )
            if row is None:
                self.reply(404, {"error": "Request ID not found."})
                return
            self.reply(200, row)
        except SubprocessError:
            self.reply(503, {"error": "Database temporarily unavailable."})

    def do_POST(self):
        if self.path != "/api/requests":
            self.reply(404, {"error": "Route not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.reply(415, {"error": "Send JSON."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048:
                self.reply(413, {"error": "Use a body of 1 to 2048 bytes."})
                return
            data = json.loads(self.rfile.read(length))
        except (ValueError, TimeoutError):
            self.reply(400, {"error": "Invalid request body."})
            return
        if not isinstance(data, dict):
            self.reply(400, {"error": "Send a JSON object."})
            return
        category, subject = data.get("category"), data.get("subject")
        if not isinstance(category, str) or category not in CATEGORIES or not isinstance(subject, str):
            self.reply(400, {"error": "Select a category and enter a subject."})
            return
        subject = subject.strip()
        if not 3 <= len(subject) <= 120 or not subject.isprintable():
            self.reply(400, {"error": "Use 3 to 120 printable characters for the subject."})
            return
        try:
            row = query(
                f"""WITH inserted AS (
                    INSERT INTO requests (id, category, subject)
                    VALUES (:'id', :'category', :'subject') RETURNING {FIELDS}
                ) SELECT row_to_json(inserted) FROM inserted;""",
                id=str(uuid4()), category=category, subject=subject,
            )
            self.reply(201, row)
        except SubprocessError:
            self.reply(503, {"error": "Database temporarily unavailable. Check before resubmitting."})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
