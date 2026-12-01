#!/usr/bin/env python3
"""Menu languages: checks sd/stickos/lang/*.lang against ui/stickui.c and writes ui/lang_en.h (the
English texts built into stickui, used when a text is missing from the SD).
- every T("key") of stickui.c (and the keys in btn_tkey, btn_prompt, pause items) is in en.lang;
- every file: known keys only, Latin-1 characters only, same %s/%d as English,
  at most 76 characters (21 for button.*); missing keys are reported (shown in English)."""
import glob, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
src = open(os.path.join(here, "stickui.c"), encoding="utf-8").read()
errors = 0

def err(msg):
    global errors
    errors += 1
    print("lang:", msg)

def read(path):
    texts, name = {}, None
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            err("%s:%d: no '='" % (os.path.basename(path), n))
            continue
        k, v = (x.strip() for x in line.split("=", 1))
        v = v.replace("\\\\", "\0").replace("\\n", "\n").replace("\0", "\\")
        if k == "language":
            name = v
        elif k in texts:
            err("%s:%d: %s twice" % (os.path.basename(path), n, k))
        else:
            texts[k] = v
    return name, texts

spec = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?[a-z]+")
en_name, en = read(os.path.join(root, "sd", "stickos", "lang", "en.lang"))
used = set(re.findall(r'T\(\s*"([a-z0-9_]+\.[a-z0-9_.]+)"\s*\)', src))
for arr in ("btn_tkey[NIN]", "btn_prompt[NIN]", 'items[] = { "pause.'):
    i = src.index(arr)
    used |= set(re.findall(r'"([a-z0-9_]+\.[a-z0-9_.]+)"', src[i:src.index(";", i)]))
for k in sorted(used - set(en)):
    err("en.lang: missing %s (used by stickui.c)" % k)
for k in sorted(set(en) - used):
    print("lang: warning, en.lang: %s is not used" % k)

for path in sorted(glob.glob(os.path.join(root, "sd", "stickos", "lang", "*.lang"))):
    f = os.path.basename(path)
    name, texts = read(path)
    if not name:
        err("%s: no 'language = <name>'" % f)
    for k, v in texts.items():
        if k not in en:
            err("%s: unknown key %s" % (f, k))
            continue
        try:
            v.encode("latin-1")
        except UnicodeEncodeError:
            err("%s: %s: not Latin-1: %r" % (f, k, v))
        if spec.findall(v) != spec.findall(en[k]):
            err("%s: %s: %%s/%%d differ from English: %r" % (f, k, v))
        limit = 21 if k.startswith("button.") else 76
        for line in v.split("\n"):
            if len(line) > limit:
                err("%s: %s: too long (%d > %d): %r" % (f, k, len(line), limit, line))
    missing = sorted(set(en) - set(texts))
    if missing:
        print("lang: warning, %s: %d texts in English: %s" % (f, len(missing), " ".join(missing)))

def c(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'

out = ["/* Made by ui/mklang.py from sd/stickos/lang/en.lang: do not edit. */",
       "static const char *const lang_builtin[][2] = {"]
out += ["    { %s, %s }," % (c(k), c(v)) for k, v in en.items()]
out += ["};", "#define NBUILTIN (sizeof(lang_builtin) / sizeof(lang_builtin[0]))", ""]
h = os.path.join(here, "lang_en.h")
text = "\n".join(out)
if not os.path.exists(h) or open(h, encoding="utf-8").read() != text:
    open(h, "w", encoding="utf-8").write(text)
print("lang: %d texts, %d languages, %s" % (len(en), len(glob.glob(os.path.join(root, "sd", "stickos", "lang", "*.lang"))),
                                          "OK" if not errors else "%d ERRORS" % errors))
sys.exit(1 if errors else 0)
