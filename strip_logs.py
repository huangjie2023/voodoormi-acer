#!/usr/bin/env python3
"""Remove every IOLog(...) call from given source files/dirs without changing logic.
Each call expression (including multi-line calls) is replaced by (void)0,
keeping the original trailing semicolon. Comments and literals are skipped.
Usage: strip_logs.py [--dry-run] <file-or-dir> [...]
"""
import os
import sys

EXTS = ('.cpp', '.hpp', '.h', '.c', '.cc', '.mm')


def strip_calls(src):
    out = []
    i = 0
    n = len(src)
    removed = 0
    while i < n:
        c = src[i]
        if c == '/' and i + 1 < n and src[i + 1] == '/':
            j = src.find('\n', i)
            j = n if j < 0 else j
            out.append(src[i:j]); i = j; continue
        if c == '/' and i + 1 < n and src[i + 1] == '*':
            j = src.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(src[i:j]); i = j; continue
        if c in ('"', "'"):
            q = c; j = i + 1
            while j < n:
                if src[j] == '\\': j += 2; continue
                if src[j] == q: j += 1; break
                j += 1
            out.append(src[i:j]); i = j; continue
        if (c == 'I' and src.startswith('IOLog', i)
                and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == '_'))
                and (i + 5 >= n or not (src[i + 5].isalnum() or src[i + 5] == '_'))):
            j = i + 5
            while j < n and src[j].isspace(): j += 1
            if j < n and src[j] == '(':
                depth = 0; k = j
                while k < n:
                    ch = src[k]
                    if ch in ('"', "'"):
                        q = ch; k += 1
                        while k < n:
                            if src[k] == '\\': k += 2; continue
                            if src[k] == q: k += 1; break
                            k += 1
                        continue
                    if ch == '/' and k + 1 < n and src[k + 1] == '/':
                        k = src.find('\n', k); k = n if k < 0 else k; continue
                    if ch == '/' and k + 1 < n and src[k + 1] == '*':
                        z = src.find('*/', k + 2); k = n if z < 0 else z + 2; continue
                    if ch == '(': depth += 1
                    elif ch == ')':
                        depth -= 1
                        if depth == 0: k += 1; break
                    k += 1
                assert depth == 0, f"unbalanced IOLog call at offset {i}"
                m = k
                while m < n and src[m] in ' \t\r\n': m += 1
                assert m < n and src[m] == ';', f"missing semicolon after IOLog at offset {i}"
                out.append('(void)0')
                i = m
                removed += 1
                continue
        out.append(c); i += 1
    return ''.join(out), removed


def main():
    args = sys.argv[1:]
    dry = '--dry-run' in args
    targets = [a for a in args if a != '--dry-run']
    assert targets, "no target given"
    files = []
    for t in targets:
        if os.path.isdir(t):
            for root, _, names in os.walk(t):
                for nm in names:
                    if nm.endswith(EXTS):
                        files.append(os.path.join(root, nm))
        else:
            assert os.path.isfile(t), f"missing {t}"
            files.append(t)
    total = 0
    for f in sorted(files):
        s = open(f, encoding='utf-8', errors='surrogateescape').read()
        new, cnt = strip_calls(s)
        if cnt:
            if not dry:
                open(f, 'w', encoding='utf-8', errors='surrogateescape').write(new)
            print(f"{f}: {cnt}")
            total += cnt
    print("total removed:", total)


if __name__ == "__main__":
    main()
