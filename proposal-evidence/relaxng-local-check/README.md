# RELAX NG local check (2026-12-13)

Builds: libxml2 tags v2.15.1 and v2.15.2, meson release build (-Dpython=disabled -Ddocs=disabled -Dzlib=disabled -Dicu=disabled), macOS, Apple clang 21, `ulimit -s` 8176 KB.

Run (XMLLINT = path to a built xmllint):

    $XMLLINT --noout --relaxng book.rng good.xml    # exit 0 on both
    $XMLLINT --noout --relaxng book.rng empty.xml   # exit 3 on both
    python3 -I gen.py 999   && $XMLLINT --noout --relaxng chain999/book.rng good.xml    # 1,000 includes: exit 0 on both
    python3 -I gen.py 1000  && $XMLLINT --noout --relaxng chain1000/book.rng good.xml   # 1,001 includes: 2.15.1 exit 0, 2.15.2 exit 5
    $XMLLINT --noout --relaxng circ/a.rng good.xml                                     # exit 5 on both (cycle detected)
    python3 -I gen.py 100000 && $XMLLINT --noout --relaxng chain100000/book.rng good.xml # 2.15.1 exit 139 (segfault, ~10 s), 2.15.2 exit 5

`gen.py N` writes chainN/: book.rng includes l0.rng, each lK.rng includes l(K+1).rng, and lN.rng defines `title`, which gives N+1 nested includes.
