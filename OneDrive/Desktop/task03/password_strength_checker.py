import argparse
import json
import re
import sys
from getpass import getpass
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

SPECIAL_CHARACTERS = r"!@#$%^&*()-_=+[]{}|;:'\",.<>/?`~"

LEVELS = [
    (0, "Very weak"),
    (2, "Weak"),
    (4, "Moderate"),
    (6, "Strong"),
    (8, "Very strong"),
]


def evaluate_password(password: str) -> dict:
    if password is None:
        password = ""

    length_score = 2 if len(password) >= 8 else 0
    uppercase_score = 2 if re.search(r"[A-Z]", password) else 0
    lowercase_score = 2 if re.search(r"[a-z]", password) else 0
    digit_score = 2 if re.search(r"\d", password) else 0
    special_score = 2 if re.search(rf"[{re.escape(SPECIAL_CHARACTERS)}]", password) else 0
    extra_length_score = 2 if len(password) >= 12 else 0

    score = (
        length_score
        + uppercase_score
        + lowercase_score
        + digit_score
        + special_score
        + extra_length_score
    )

    missing = []
    if len(password) < 8:
        missing.append("At least 8 characters")
    if not re.search(r"[A-Z]", password):
        missing.append("An uppercase letter")
    if not re.search(r"[a-z]", password):
        missing.append("A lowercase letter")
    if not re.search(r"\d", password):
        missing.append("A number")
    if not re.search(rf"[{re.escape(SPECIAL_CHARACTERS)}]", password):
        missing.append("A special character")

    level = get_strength_level(score)

    return {
        "password": password,
        "score": score,
        "level": level,
        "criteria": {
            "length": len(password),
            "has_uppercase": bool(uppercase_score),
            "has_lowercase": bool(lowercase_score),
            "has_digit": bool(digit_score),
            "has_special_char": bool(special_score),
            "extra_length": len(password) >= 12,
        },
        "missing": missing,
    }


def get_strength_level(score: int) -> str:
    for threshold, label in reversed(LEVELS):
        if score >= threshold:
            return label
    return "Very weak"


def format_feedback(result: dict) -> str:
    lines = [
        f"Password strength: {result['level']} ({result['score']}/12)",
        f"Length: {result['criteria']['length']} characters",
        "Criteria met:",
    ]

    criteria_map = [
        ("has_uppercase", "Uppercase letter"),
        ("has_lowercase", "Lowercase letter"),
        ("has_digit", "Number"),
        ("has_special_char", "Special character"),
        ("extra_length", "12+ character length bonus"),
    ]

    for key, label in criteria_map:
        status = "✔" if result["criteria"][key] else "✖"
        lines.append(f"  {status} {label}")

    if result["missing"]:
        lines.append("\nImprove your password by adding:")
        for item in result["missing"]:
            lines.append(f"  - {item}")

    if result["level"] in ["Strong", "Very strong"]:
        lines.append("\nGreat job! Your password meets recommended strength criteria.")
    elif result["level"] == "Moderate":
        lines.append("\nYour password is OK, but it could be stronger.")
    else:
        lines.append("\nYour password is weak. Use a longer phrase with mixed character types.")

    return "\n".join(lines)


HTML_PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Password Strength Checker</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
  <style>
    :root{--bg:#0f1724;--card:#0b1220;--muted:#9aa4b2;--accent:#6ee7b7;--accent-2:#60a5fa}
    html,body{height:100%;margin:0;font-family:Inter,system-ui,Segoe UI,Roboto,Arial,sans-serif;background:linear-gradient(180deg,#071029 0%, #0f1724 60%);color:#e6eef8}
    .wrap{min-height:100%;display:flex;align-items:center;justify-content:center;padding:3rem}
    .card{width:100%;max-width:760px;background:linear-gradient(180deg,rgba(255,255,255,0.03),rgba(255,255,255,0.02));border-radius:14px;padding:28px;box-shadow:0 10px 40px rgba(2,6,23,0.6);border:1px solid rgba(255,255,255,0.04)}
    .header{display:flex;align-items:center;gap:14px}
    .logo{width:48px;height:48px;border-radius:10px;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,var(--accent),var(--accent-2));font-weight:700;color:#04263b}
    h1{margin:0;font-size:1.25rem}
    p.lead{margin:6px 0 18px;color:var(--muted);font-size:0.95rem}
    form{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:center}
    .input-wrap{display:flex;flex-direction:column}
    label{font-size:0.85rem;color:var(--muted);margin-bottom:6px}
    input[type=password]{padding:12px 14px;border-radius:10px;border:1px solid rgba(255,255,255,0.06);background:rgba(255,255,255,0.02);color:inherit;font-size:1rem}
    button{padding:12px 18px;border-radius:10px;border:none;background:linear-gradient(90deg,var(--accent),var(--accent-2));color:#04263b;font-weight:700;cursor:pointer}
    .result{margin-top:18px;background:rgba(255,255,255,0.02);padding:14px;border-radius:10px;border:1px solid rgba(255,255,255,0.02)}
    .strength-line{display:flex;align-items:center;justify-content:space-between;gap:12px}
    .meter{height:12px;background:rgba(255,255,255,0.04);border-radius:8px;overflow:hidden;margin-top:8px}
    .meter > .bar{height:100%;width:0%;background:linear-gradient(90deg,#ff7a7a,#ffd36e);transition:width 360ms ease,background 360ms ease}
    .criteria{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
    .chip{background:rgba(255,255,255,0.03);padding:6px 10px;border-radius:999px;border:1px solid rgba(255,255,255,0.02);font-size:0.9rem}
    .suggest{margin-top:12px;color:var(--muted);font-size:0.95rem}
    @media (max-width:640px){form{grid-template-columns:1fr} .header{gap:10px}}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <div class="header">
        <div class="logo">PW</div>
        <div>
          <h1>Password Strength Checker</h1>
          <p class="lead">Quickly evaluate password strength and get clear improvement tips.</p>
        </div>
      </div>

      <form id="password-form" method="post" action="/evaluate" autocomplete="off">
        <div class="input-wrap">
          <label for="password">Enter password</label>
          <input type="password" id="password" name="password" placeholder="Type a strong password…" required />
          <div style="margin-top:8px;font-size:0.85rem;color:var(--muted)">Passwords are evaluated locally on the server; nothing is stored.</div>
        </div>
        <div>
          <button type="submit">Check</button>
        </div>
      </form>

      <div id="result" class="result"><!--RESULT--></div>
    </div>
  </div>

  <script>
    window.addEventListener('load', function () {
      var form = document.getElementById('password-form');
      var resultEl = document.getElementById('result');

      function colorForScore(score){
        if(score >= 10) return 'linear-gradient(90deg,#34d399,#60a5fa)';
        if(score >= 7) return 'linear-gradient(90deg,#fbbf24,#60a5fa)';
        return 'linear-gradient(90deg,#fb7185,#f59e0b)';
      }

      function renderResult(data){
        var pct = Math.round((data.score / 12) * 100);
        var html = '';
        html += '<div class="strength-line"><div style="font-weight:700">' + data.level + '</div><div style="opacity:0.8;font-size:0.95rem">' + data.score + '/12</div></div>';
        html += '<div class="meter"><div class="bar" style="width:' + pct + '%;background:' + colorForScore(data.score) + '"></div></div>';
        html += '<div class="criteria">';
        html += '<div class="chip">' + (data.criteria.has_uppercase ? '✔' : '✖') + ' Upper</div>';
        html += '<div class="chip">' + (data.criteria.has_lowercase ? '✔' : '✖') + ' Lower</div>';
        html += '<div class="chip">' + (data.criteria.has_digit ? '✔' : '✖') + ' Number</div>';
        html += '<div class="chip">' + (data.criteria.has_special_char ? '✔' : '✖') + ' Special</div>';
        html += '<div class="chip">' + (data.criteria.extra_length ? '✔' : '✖') + ' 12+</div>';
        html += '</div>';
        if(data.missing && data.missing.length){ html += '<div class="suggest"><strong>Improve by:</strong> ' + data.missing.join(', ') + '</div>'; }
        html += '<div style="margin-top:10px;color:var(--muted);font-size:0.95rem">' + data.feedback.replace(/\n/g,'<br>') + '</div>';
        return html;
      }

      function evaluatePassword(event){
        event.preventDefault();
        var password = document.getElementById('password').value;
        if(!password){ resultEl.innerHTML = '<div style="color:#fca5a5">Please enter a password.</div>'; return false; }

        fetch('/evaluate',{
          method:'POST',
          headers:{'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'},
          body:'password=' + encodeURIComponent(password)
        }).then(function(res){ if(!res.ok) throw new Error('Failed to evaluate password'); return res.json(); })
        .then(function(data){ resultEl.innerHTML = renderResult(data); })
        .catch(function(err){ resultEl.innerHTML = '<div style="color:#fca5a5">' + err.message + '</div>'; });

        return false;
      }

      form.onsubmit = evaluatePassword;
    });
  </script>
</body>
</html>
"""


def render_result_html(result: dict) -> str:
    pct = round((result['score'] / 12) * 100)
    bar_color = '#34d399' if result['score'] >= 10 else ('#fbbf24' if result['score'] >= 7 else '#fb7185')
    parts = []
    parts.append(f"<div class=\"strength-line\"><div style=\"font-weight:700\">{result['level']}</div><div style=\"opacity:0.8;font-size:0.95rem\">{result['score']}/12</div></div>")
    parts.append(f"<div class=\"meter\"><div class=\"bar\" style=\"width:{pct}%;background:linear-gradient(90deg,{bar_color},#60a5fa)\"></div></div>")
    parts.append('<div class=\"criteria\">')
    parts.append(f"<div class=\"chip\">{'✔' if result['criteria']['has_uppercase'] else '✖'} Upper</div>")
    parts.append(f"<div class=\"chip\">{'✔' if result['criteria']['has_lowercase'] else '✖'} Lower</div>")
    parts.append(f"<div class=\"chip\">{'✔' if result['criteria']['has_digit'] else '✖'} Number</div>")
    parts.append(f"<div class=\"chip\">{'✔' if result['criteria']['has_special_char'] else '✖'} Special</div>")
    parts.append(f"<div class=\"chip\">{'✔' if result['criteria']['extra_length'] else '✖'} 12+</div>")
    parts.append('</div>')
    if result['missing']:
        parts.append('<div class=\"suggest\"><strong>Improve by:</strong> ' + ', '.join(result['missing']) + '</div>')
    parts.append('<div style=\"margin-top:10px;color:var(--muted);font-size:0.95rem\">' + format_feedback(result).replace('\n','<br>') + '</div>')
    return ''.join(parts)


def render_page(result_html: str = '') -> str:
    return HTML_PAGE_TEMPLATE.replace('<!--RESULT-->', result_html)


class PasswordStrengthRequestHandler(BaseHTTPRequestHandler):
    def _send_html(self, content: str) -> None:
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))

    def _send_json(self, payload: dict) -> None:
        content = json.dumps(payload)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        # Always serve the main page for GET requests. Do NOT accept passwords via query string
        # to avoid exposing sensitive data in URLs.
        if path in ('/', '/index.html', '/evaluate'):
            self._send_html(render_page())
            return

        self.send_error(404, 'Not Found')

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != '/evaluate':
            self.send_error(404, 'Not Found')
            return

        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8')
        form = parse_qs(body)
        password = form.get('password', [''])[0]
        result = evaluate_password(password)
        result['feedback'] = format_feedback(result)

        accept_header = self.headers.get('Accept', '')
        if 'application/json' in accept_header:
            self._send_json(result)
        else:
            self._send_html(render_page(render_result_html(result)))

    def do_HEAD(self) -> None:
        path = urlparse(self.path).path
        if path in ('/', '/index.html'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
        else:
            self.send_error(404, 'Not Found')

    def log_message(self, format: str, *args) -> None:
        return


def run_web_server(port: int = 8000) -> int:
    server = HTTPServer(('0.0.0.0', port), PasswordStrengthRequestHandler)
    print(f'Serving password strength checker at http://127.0.0.1:{port}/')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nShutting down server.')
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Password Complexity Checker")
    parser.add_argument("password", nargs="?", help="Password to evaluate")
    parser.add_argument("--web", action="store_true", help="Run the password checker as a web page")
    parser.add_argument("--port", type=int, default=8000, help="Port for the web server")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.web:
        return run_web_server(args.port)

    if args.password is None:
        try:
            args.password = getpass("Enter password: ")
        except (KeyboardInterrupt, EOFError):
            print("\nInput cancelled.")
            return 1

    result = evaluate_password(args.password)
    print(format_feedback(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
