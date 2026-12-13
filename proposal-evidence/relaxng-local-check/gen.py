import sys,os
n=int(sys.argv[1]); d=f"chain{n}"; os.makedirs(d,exist_ok=True)
NS='xmlns="http://relaxng.org/ns/structure/1.0"'
for i in range(n):
    open(f"{d}/l{i}.rng","w").write(f'<grammar {NS}><include href="l{i+1}.rng"/></grammar>')
open(f"{d}/l{n}.rng","w").write(f'<grammar {NS}><define name="title"><element name="title"><text/></element></define></grammar>')
open(f"{d}/book.rng","w").write(f'<grammar {NS}><include href="l0.rng"/><start><element name="book"><ref name="title"/></element></start></grammar>')
