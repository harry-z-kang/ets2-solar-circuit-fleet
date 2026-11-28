"""Verify fleet exports, accessory routing, preservation, and optional Blender views."""
from pathlib import Path
import argparse,hashlib,json,re,struct,zipfile
from PIL import Image
from build_feedback_fix import assignments

ROOT=Path(__file__).resolve().parent.parent
RELEASE=json.loads((ROOT/'source/release.json').read_text())
VERSION=RELEASE['version']

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--renders',type=Path);a=p.parse_args()
    baseline=json.loads((ROOT/'source/truck-fleet-baseline.json').read_text())
    config=json.loads((ROOT/'source/blender-fleet-vehicles.json').read_text())
    layouts=json.loads((ROOT/'source/truck-fleet-calibration.json').read_text())
    aux=json.loads((ROOT/'source/truck-fleet-accessory-calibration.json').read_text())
    overrides=json.loads((ROOT/'source/truck-fleet-accessories.json').read_text());checks=[]
    def check(name,ok):checks.append({'check':name,'passed':bool(ok)})
    digest=lambda b:hashlib.sha256(b).hexdigest()
    textures=set(layouts)|set(aux)|{'fleet-solid-white','fleet-solid-navy'}
    with zipfile.ZipFile(ROOT/'mods'/RELEASE['modules']['trucks']) as z:
        members=set(z.namelist());check('Archive integrity',z.testzip() is None);check('No duplicate members',len(members)==len(z.namelist()))
        jobs={n for n in members if '/paint_job/' in n and '/accessory/' not in n and n.endswith('.sii')}
        check('77 paint definitions retained',len(jobs)==77)
        check('All remaining 76 paint definitions inspected',set(v['paint_definition'] for v in config.values())==jobs-{'dlc_volvo_fh_2024/def/vehicle/truck/volvo.fh_2024/paint_job/gtsrsc_3.sii'})
        check('Mod Manager version '+VERSION,'package_version: "'+VERSION+'"' in z.read('manifest.sii').decode())
        for n,sha in baseline['truck_members'].items():
            allowed=n in overrides or n in {'Description.txt','manifest.sii'} or n.endswith('.dds') and Path(n).stem in layouts
            if not allowed:check('Preserved '+n,n in members and digest(z.read(n))==sha)
        for n in members-set(baseline['truck_members']):
            check('Only authored additions '+n,n in overrides or '/gtsr_solar/' in n or n.startswith('gtsr_solar/'))
        for name in textures:
            src=ROOT/'textures'/f'{name}.dds';paths=[n for n in members if n.endswith('/'+name+'.dds')]
            check('Export packaged '+name,bool(paths) and all(z.read(n)==src.read_bytes() for n in paths))
            im=Image.open(ROOT/'textures'/f'{name}.png');raw=src.read_bytes()
            check('DDS dimensions '+name,struct.unpack_from('<II',raw,12)==(im.height,im.width))
            check('DDS mip chain '+name,struct.unpack_from('<I',raw,28)[0]==max(im.size).bit_length())
            check('Authored base '+name,Image.open(ROOT/'artwork/fleet-bases'/f'{name}.png').tobytes()==im.convert('RGB').tobytes())
        for member,mapping in overrides.items():
            check('Accessory definition exists '+member,member in members)
            if member not in members:continue
            actual=assignments(z.read(member).decode());check('Accessory routing '+member,all(actual.get(k)==v for k,v in mapping.items()))
            for texture in set(actual.values()):
                check('Accessory texture exists '+texture,any(n.endswith('/'+texture+'.tobj') for n in members))
        views={'left','right','front-left','front-right'}
        for key,v in config.items():
            member=v['paint_definition'].replace('/paint_job/','/paint_job/accessory/');mapping=assignments(z.read(member).decode())
            for part in v['parts']:
                ident=part.get('accessory_id')
                if ident:check('Preview mapping '+key+' '+ident,mapping.get(ident,v['texture'])==part['texture'])
            if a.renders:
                report_path=a.renders/key/'studio/inspection.json'
                check('Saved scene report '+key,report_path.exists())
                if not report_path.exists():continue
                report=json.loads(report_path.read_text());rendered={r['view'] for r in report.get('renders',[])}
                check('Four views '+key,rendered==views and all(Path(r['path']).exists() for r in report.get('renders',[])))
                for part in v['parts']:
                    if part.get('wheel_root') and part.get('accessory_id'):
                        check('Heavy chassis paint loaded '+key,any(m['model']==part['model'] and m.get('paint_texture')==part['texture'] for m in report.get('models',[])))
                    elif part.get('texture') in aux:
                        check('Calibrated accessory paint loaded '+key+' '+part['texture'],part['texture'] in report.get('paint_textures',{}))
                for name,t in report.get('paint_textures',{}).items():
                    paths=[n for n in members if n.endswith('/'+name+'.dds')]
                    check('Rendered packaged DDS '+key+' '+name,bool(paths) and all(digest(z.read(n))==t['sha256'] for n in paths))
    for name,sha in baseline['preserved_modules'].items():
        current=re.sub(r'-v[0-9.]+\.scs$', '-v'+VERSION+'.scs',name)
        payloads=baseline.get('preserved_module_payloads',{}).get(name)
        if payloads:
            with zipfile.ZipFile(ROOT/'mods'/current) as z:
                check('Preserved module payloads '+current,set(z.namelist())-{'manifest.sii','Description.txt'}==set(payloads) and all(digest(z.read(n))==h for n,h in payloads.items()))
        else:check('Preserved module '+current,digest((ROOT/'mods'/current).read_bytes())==sha)
    report={'version':VERSION,'baseline_commit':baseline['commit'],'paint_definitions_checked':len(config),'families':len({v['paint_definition'].split('/truck/')[1].split('/')[0] for v in config.values()}),'main_maps':len(layouts),'accessory_maps':len(aux)+2,'blender_views':len(config)*4 if a.renders else 0,'game_runtime_tested':False,'checks_passed':sum(c['passed'] for c in checks),'checks_total':len(checks),'failures':[c for c in checks if not c['passed']],'checks':checks}
    (ROOT/'source/truck-fleet-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2));assert not report['failures']

if __name__=='__main__':main()
