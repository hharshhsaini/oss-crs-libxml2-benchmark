# Runnable baseline case: xmlregexp NXT out-of-bounds read (2026-12-13)

A real, OSS-CRS-runnable libxml2 case, reached by the existing `regexp` fuzz harness.

- Bug class: out-of-bounds read (fix adds a bounds check)
- Component: xmlregexp.c, NXT macro, used by xmlFAParsePosCharGroup
- Vulnerable commit: c94eb021 (= tag v2.15.3)
- Fix commit: 76fe08d9 "xmlregexp: Prevent out-of-bounds read in NXT macro", dated 2026-09-01, in tag v2.15.4. Upstream issue GNOME/libxml2#1099
- Harness: `regexp` (fuzz/regexp.c calls xmlRegexpCompile on the first input string)
- Proof-of-vulnerability input: the 3-byte regexp `[\u` (file pov_regexp.bin)

Fix diff (xmlregexp.c):
    -#define NXT(index) (ctxt->cur[index])
    +#define NXT(index) (((size_t)(ctxt->cur + index - ctxt->string) < ctxt->len) ? ctxt->cur[index] : 0)

In a `[ ... ]` char group, `\u` makes the parser look ahead with NXT(6). With input `[\u`
there is nothing 6 bytes ahead, so the unchecked macro reads past the buffer.

## Reproduce (meson, ASan)

Build each commit as a static lib with -Db_sanitize=address,undefined, then:

    clang -I include -I <build> -fsanitize=address,undefined rtest.c <build>/libxml2.a -liconv -o rtest
    ASAN_OPTIONS=detect_leaks=0 ./rtest pov_regexp.bin

Observed:
- v2.15.3 (c94eb021): AddressSanitizer heap-buffer-overflow, READ of size 1, in
  xmlFAParsePosCharGroup -> xmlFAParseCharGroup -> xmlFAParseCharClass. Process aborts.
- Fix (76fe08d9): prints "compiled, len=3" and exits cleanly. Same input, no crash.

rtest.c reads a file and passes its bytes to xmlRegexpCompile, mirroring what the
`regexp` harness does with its first input string.

## Corpus differential

`regexp_bench.py <vuln_rtest> <fixed_rtest> <libxml2>/test/regexp` runs every
`=>`-prefixed corpus pattern on both builds and then the crafted truncated
escapes. Observed: 29 corpus patterns agree on both builds; `[\u` and `[\u00`
abort (SIGABRT) on the vulnerable build and compile cleanly on the fix; the
other crafted inputs do not crash on either.
