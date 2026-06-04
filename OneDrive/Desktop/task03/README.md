# Password Complexity Checker

A simple Python tool that evaluates password strength based on length, uppercase letters, lowercase letters, numbers, and special characters.

## Usage

Run the checker with an optional password argument:

```bash
python password_strength_checker.py "MyP@ssw0rd!"
```

Or run without an argument to enter a password securely:

```bash
python password_strength_checker.py
```

Run the checker as a web page:

```bash
python password_strength_checker.py --web
```

Open your browser to:

```text
http://127.0.0.1:8000/
```

You can choose a custom port with:

```bash
python password_strength_checker.py --web --port 8080
```

## Feedback

The tool returns:
- Password strength level
- Score out of 8
- Which criteria were met
- Suggestions for improvement
