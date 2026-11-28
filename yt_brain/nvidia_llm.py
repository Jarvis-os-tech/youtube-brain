#!/usr/bin/env python3
"""OpenAI-compatible CLI shim for NVIDIA NIM, mimicking `opencode run`."""
import argparse, json, os, sys, urllib.request, urllib.error

API_KEY = os.environ.get("NVIDIA_API_KEY", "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")
ENDPOINT = os.environ.get("NVIDIA_ENDPOINT", "https://integrate.api.nvidia.com/v1/chat/completions")
DEFAULT_MODEL = os.environ.get("NVIDIA_MODEL", "minimaxai/minimax-m3.1-flash")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("subcommand", nargs="?")
    parser.add_argument("-m", "--model", default=None)
    parser.add_argument("payload", nargs="*")
    args = parser.parse_args()

    payload = " ".join(args.payload).strip()
    if not payload:
        payload = sys.stdin.read().strip()
    if not payload:
        print("empty payload", file=sys.stderr)
        sys.exit(2)

    model = args.model or DEFAULT_MODEL
    # strip provider prefix if passed like opencode/...
    if "/" in model and model.split("/")[0] in ("opencode", "nvidia"):
        model = model.split("/", 1)[1]
    if model.endswith("-free"):
        model = DEFAULT_MODEL

    body = {
        "model": model,
        "messages": [{"role": "user", "content": payload}],
        "temperature": 0.2,
        "max_tokens": 2048,
    }
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        ENDPOINT, data=data, headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            out = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")
        print(f"HTTP {e.code}: {err[:500]}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    try:
        msg = out["choices"][0]["message"]
        text = msg.get("content")
        if text is None:
            text = msg.get("reasoning_content") or msg.get("reasoning")
    except Exception:
        print(json.dumps(out)[:500], file=sys.stderr)
        sys.exit(1)
    if not text:
        print("empty content", file=sys.stderr)
        sys.exit(1)
    print(str(text).strip())


if __name__ == "__main__":
    main()
