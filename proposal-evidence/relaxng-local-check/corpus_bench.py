import os, glob, subprocess, sys
root=sys.argv[1]; x1=sys.argv[2]; x2=sys.argv[3]
cdir=os.path.join(root,"test","relaxng")
def run(xmllint, rng, doc):
    try:
        p=subprocess.run([xmllint,"--noout","--relaxng",rng,doc],
            capture_output=True,timeout=60)
        return p.returncode
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
pairs=[]
for rng in sorted(glob.glob(os.path.join(cdir,"*.rng"))):
    stem=os.path.basename(rng)[:-4]
    docs=sorted(glob.glob(os.path.join(cdir,stem+"_*.xml")))
    for d in docs: pairs.append((rng,d))
agree=disagree=0; diffs=[]
for rng,doc in pairs:
    r1=run(x1,rng,doc); r2=run(x2,rng,doc)
    if r1==r2: agree+=1
    else:
        disagree+=1
        diffs.append((os.path.basename(rng),os.path.basename(doc),r1,r2))
print(f"schemas={len(set(p[0] for p in pairs))} pairs={len(pairs)}")
print(f"agree={agree} disagree={disagree} agreement_rate={100*agree/len(pairs):.1f}%")
print("-- disagreements (schema, doc, 2.15.1_exit, 2.15.2_exit):")
for d in diffs: print("  ",d)
