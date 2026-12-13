#!/usr/bin/env python3
"""Differential on the libxml2 regexp corpus plus crafted truncated escapes.

Usage:
    regexp_bench.py <vuln_rtest> <fixed_rtest> <corpus_dir>

<vuln_rtest>/<fixed_rtest> are the rtest binary built against the vulnerable
(tag v2.15.3) and fixed commits; see README.md. <corpus_dir> is test/regexp
from a libxml2 checkout. Exit -6 is SIGABRT from AddressSanitizer.
"""
import os, glob, subprocess, sys, tempfile

def run(binary, rx):
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(rx); path = f.name
    try:
        return subprocess.run([binary, path], capture_output=True,
            env=dict(os.environ, ASAN_OPTIONS="detect_leaks=0")).returncode
    finally:
        os.unlink(path)

def regexps(fn):
    return [ln.rstrip(b'\n')[2:] for ln in open(fn, 'rb')
            if ln.startswith(b'=>')]

def main():
    vuln, fixed, corpus = sys.argv[1], sys.argv[2], sys.argv[3]
    agree = dis = 0; det = []
    for f in sorted(glob.glob(os.path.join(corpus, "*"))):
        if not os.path.isfile(f): continue
        for rx in regexps(f):
            if not rx: continue
            r1, r2 = run(vuln, rx), run(fixed, rx)
            if r1 == r2: agree += 1
            else: dis += 1; det.append((os.path.basename(f), rx[:30], r1, r2))
    print(f"corpus regexps={agree+dis} agree={agree} disagree={dis}")
    for d in det: print("  ", d)
    print("-- crafted truncated char-group escapes:")
    for rx in [b'[\\u', b'[\\', b'[\\x', b'[a-\\u', b'[\\u00', b'[\\p']:
        print(f"  {rx!r:12} vuln_exit={run(vuln, rx)} fix_exit={run(fixed, rx)}")

if __name__ == "__main__":
    main()
