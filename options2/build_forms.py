"""Construct optional drop-in text-only patches. Never writes outside options2."""
from pathlib import Path
import hashlib, re, json
here=Path(__file__).resolve().parent
roots={'174':Path("E:/cadence17.4/SPB_17.4"),'166':Path("C:/Cadence/SPB_16.6")}
sha=lambda b:hashlib.sha256(b).hexdigest()
catalog=json.loads((here.parent/'forms/qa/out/manifest.json').read_text("utf8"))
changes={
    "acon_mini.form":{"acon_shove_vias":{"最小":"最小","完整":"完全"},"acon_smooth_level":{"最小":"轻度","完整":"全面","超级":"增强"}},
    "sld_mini.form":{"sld_shove_vias":{"最小":"最小","完整":"完全"},"sld_smooth_level":{"最小":"轻度","完整":"全面","超级":"增强"}},
    "dynshape_msm.form":{"CHECKLIST":{"正交":"直角","圆形":"圆角","% of Short Edge":"短边占比 %"}},
    "dtun_mini.form":{"TEXT":{"当前间隙:":"当前间距:"}},
    "detune_mini.form":{"CHECKLIST":{"移除时序凸点":"移除延时绕线","移除相位凸点":"移除相位绕线"}}
}
pat=re.compile(rb'^(?:[ \t]*POPUP[ \t]+<([^>\r\n]+)>|[ \t]*(CHECKLIST|TEXT)[ \t]+)([^\r\n]*)',re.M)
def compile_one(b, choices):
    output=bytearray();cursor=0
    record=[]
    for m in pat.finditer(b):
        cmd=(m[1] or m[2]).decode("ascii")
        if cmd not in choices:continue
        quoted=list(re.finditer(rb'"([^"\r\n]*)"',m[3]))
        candidates=quoted[::2] if m[1] else quoted[:1]
        for term in candidates:
            text=term[1].decode("gbk")
            replacement=choices[cmd].get(text,text)
            if text==replacement:continue
            if cmd=="CHECKLIST" and text in ("正交","圆形"):assert m[3].endswith(b'"corners"')
            if cmd=="CHECKLIST" and text=="% of Short Edge":assert m[3].endswith(b'"corner"')
            assert replacement.count('%')==text.count('%')
            assert not any(s in replacement for s in ('"', '\n', '\r', '\\'))
            start=m.start(3)+term.start(1); end=m.start(3)+term.end(1)
            assert b[start:end]==text.encode('gbk')
            output.extend(b[cursor:start]);output.extend(replacement.encode("gbk"));cursor=end
            record.append([start,cmd,text,replacement])
    output.extend(b[cursor:])
    result=bytes(output)
    # Separately undo all edits, checking code, return values and control IDs.
    shift=0;revert=bytearray(result)
    for start,cmd,text,replacement in record:
        old=text.encode('gbk');new=replacement.encode('gbk')
        assert revert[start:start+len(new)]==new
        revert[start:start+len(new)]=old
    assert bytes(revert)==b and result.decode("gbk").encode("gbk")==result
    assert re.sub(rb'"[^"\r\n]*"',b'""',b)==re.sub(rb'"[^"\r\n]*"',b'""',result)
    return result,record

def run():
    manifest={}
    for v,root in roots.items():
        dest=here/'patch'/v
        dest.mkdir(exist_ok=True,parents=True)
        mf={}
        for name,settings in changes.items():
            src=root/'share/local/pcb/forms'/name
            b=src.read_bytes()
            if sha(b)!=catalog[v]['files'][name]['output']:
                raise ValueError(str(src)+' differs from the verified translation baseline')
            data,changed=compile_one(b,settings)
            assert changed
            (dest/name).write_bytes(data)
            mf[name]={'original':sha(b),'updated':sha(data),'edits':changed}
        manifest[v]=mf
        print(v,{k:len(row['edits'])for k,row in mf.items()})
    (here/'patch/manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':run()
