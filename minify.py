#!/usr/bin/env python3
"""Make minified copies of the site's CSS and JS (review item 74).

    python3 minify.py

Edit the readable files (assets/css/hgsl.css, assets/js/*.js), then run this.
It writes hgsl.min.css and *.min.js next to them; the pages load the .min files.

Deliberately conservative: it removes comments and surplus whitespace only.
In JS every line break is kept, so automatic semicolon insertion cannot change
behaviour. After writing, it re-reads both versions and checks that their
token sequences are identical, and stops with an error if they are not.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = ["assets/css/hgsl.css"]
JS = ["assets/js/hgsl.js", "assets/js/forms.js", "assets/js/assistant.js"]

# Characters after which a "/" starts a regex literal rather than a division.
REGEX_AFTER = set("(,=:[!&|?{};+-*%<>~^")
REGEX_KEYWORDS = ("return", "typeof", "case", "do", "else", "in", "of", "void")


def js_tokens(src):
    """Yield (kind, text) for JS source: str, tpl, regex, comment, ws, code."""
    i, n, last = 0, len(src), ""
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            yield "comment", src[i:j]; i = j; continue
        if src.startswith("/*", i):
            j = src.index("*/", i + 2) + 2
            yield "comment", src[i:j]; i = j; continue
        if c in "'\"`":
            j = i + 1
            while src[j] != c:
                j += 2 if src[j] == "\\" else 1
            yield ("tpl" if c == "`" else "str"), src[i:j + 1]; last = c; i = j + 1; continue
        if c == "/" and (last == "" or last in REGEX_AFTER or last in REGEX_KEYWORDS):
            j, in_class = i + 1, False
            while True:
                ch = src[j]
                if ch == "\\": j += 2; continue
                if ch == "[": in_class = True
                elif ch == "]": in_class = False
                elif ch == "/" and not in_class: break
                j += 1
            j += 1
            while j < n and src[j].isalpha(): j += 1
            yield "regex", src[i:j]; last = "x"; i = j; continue
        if c.isspace():
            j = i
            while j < n and src[j].isspace(): j += 1
            yield "ws", src[i:j]; i = j; continue
        m = re.match(r"[A-Za-z0-9_$.]+", src[i:])
        if m:
            yield "code", m.group(0); last = m.group(0); i += len(m.group(0)); continue
        yield "code", c; last = c; i += 1


def minify_js(src):
    out = []
    for kind, text in js_tokens(src):
        if kind == "comment":
            continue
        if kind == "ws":
            out.append("\n" if "\n" in text else " ")
        else:
            out.append(text)
    lines = [ln.strip() for ln in "".join(out).split("\n")]
    return "\n".join(ln for ln in lines if ln) + "\n"


def minify_css(src):
    parts = re.split(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')""", src)
    out = []
    for k, part in enumerate(parts):
        if k % 2:  # quoted string: keep as is
            out.append(part); continue
        part = re.sub(r"/\*.*?\*/", "", part, flags=re.S)
        part = re.sub(r"\s+", " ", part)
        part = re.sub(r"\s*([{};,])\s*", r"\1", part)
        part = part.replace(";}", "}")
        out.append(part)
    return "".join(out).strip() + "\n"


def css_tokens(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return [t for t in re.split(r"(\s+|[{};,])", src) if t and not t.isspace() and t != ";"]


def check(path, a, b, kind):
    if kind == "js":
        ta = [t for k, t in js_tokens(a) if k not in ("ws", "comment")]
        tb = [t for k, t in js_tokens(b) if k not in ("ws", "comment")]
    else:
        ta, tb = css_tokens(a), css_tokens(b)
    if ta != tb:
        sys.exit(f"STOP: minified {path} does not match the original token for token")


def main():
    for rel, kind in [(p, "css") for p in CSS] + [(p, "js") for p in JS]:
        path = os.path.join(HERE, rel)
        src = open(path, encoding="utf-8").read()
        mini = minify_css(src) if kind == "css" else minify_js(src)
        check(rel, src, mini, kind)
        root, ext = os.path.splitext(path)
        open(root + ".min" + ext, "w", encoding="utf-8").write(mini)
        print(f"{rel}: {len(src.encode()):,} -> {len(mini.encode()):,} bytes")


if __name__ == "__main__":
    main()
