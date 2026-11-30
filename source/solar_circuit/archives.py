"""Update selected archive members, preserving unrelated vehicle payloads."""
import re,zipfile

def update_archive(seed,target,replacements,additions=None,remove=(),version=None,description=None):
    additions = additions or {}
    target.parent.mkdir(parents=True, exist_ok=True)
    temp=target.with_suffix('.scs.tmp')
    with zipfile.ZipFile(seed) as z,zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
        seen=set()
        for name in z.namelist():
            if name in remove:continue
            raw=replacements.get(name,additions.get(name,z.read(name)))
            if name=='manifest.sii' and version is not None:raw=re.sub(r'package_version:\s*"[^"]+"',f'package_version: "{version}"',raw.decode()).encode()
            if name=='Description.txt' and description is not None:raw=description.encode()
            out.writestr(name,raw);seen.add(name)
        for name,raw in additions.items():
            if name not in seen:out.writestr(name,raw)
    with zipfile.ZipFile(temp) as z:assert z.testzip() is None
    temp.replace(target)
