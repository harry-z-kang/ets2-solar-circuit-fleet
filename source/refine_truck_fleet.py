"""Calibrate the fleet against local SCS meshes, then rebuild our paint assets.

Calibration needs private ConverterPIX exports and extracted definitions. The
stored PNG bases contain only authored colors and marks, never game textures.
A normal rebuild uses those bases and does not require the game or Blender.
"""
from pathlib import Path
import argparse,base64,hashlib,json,math,re,xml.etree.ElementTree as ET,zipfile
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops,ImageStat
from scs_midformat import read_model,locators,transform,attachment
from build_accessory_fix import clip
from build_feedback_fix import assignments
from build_mercedes_daf import accessory_text
from build_truck_expansion import svg,tobj
from build_panel_refinement import package
from rebuild import encode_dds

ROOT=Path(__file__).resolve().parent.parent
RELEASE=json.loads((ROOT/'source/release.json').read_text())
VERSION=RELEASE['version']
NAVY=(5,30,57);GOLD=(179,144,81);WHITE=(255,255,255)
UPPER={'mirror','s_mirror','f_mirror','sunshld','sunshield'}
LOWER={'f_bumper','r_bumper','f_fender','r_fender','fender','f_inlay','f_intake','doorstep','sideskirt','sideskirts','s_skirt','b_grill','b_bumper','f_bump_c','f_bump_b','f_bump_s','f_lamp','f_headl','headlight','f_fender_chs','f_fendr_chs','f_fender_cab','f_inlay_chs','f_inlay_cab','f_light_chs','f_light_bmp','f_intake_chs','f_intk_b_chs','cab_doorstep','r_fendr_top'}

def dump(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')

def triangles(models,part,attachment=None):
    mats,pieces=read_model(models/part['model'],part.get('variant','default'),part.get('look','default'))
    for p in pieces:
        if 'truckpaint' not in mats[p['material']]['effect']:continue
        s=p['streams'];uv=s[p['aliases']['_TEXCOORD1']]
        for ids in p['triangles']:
            points=[transform(s['_POSITION'][i],attachment) for i in ids]
            normal=[transform(s['_NORMAL'][i],attachment,True) for i in ids]
            side=0
            if abs(sum(n[0] for n in normal)/3)>.72 and abs(sum(v[0] for v in points)/3)>.8:
                side=-1 if sum(v[0] for v in points)<0 else 1
            yield ([(*points[j],uv[i][0]*4096,uv[i][1]*4096) for j,i in enumerate(ids)],side)

def solve(p,q):
    # Affine coefficients for a scalar field, evaluated at three UV vertices.
    (x0,y0),(x1,y1),(x2,y2)=p
    det=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
    if abs(det)<1e-8:return None
    a=((q[1]-q[0])*(y2-y0)-(q[2]-q[0])*(y1-y0))/det
    b=((x1-x0)*(q[2]-q[0])-(x2-x0)*(q[1]-q[0]))/det
    return a,b,q[0]-a*x0-b*y0

def colors(tris,height,size=4096):
    masks={k:Image.new('L',(size,size)) for k in ['all','navy','gold']};d={k:ImageDraw.Draw(v) for k,v in masks.items()}
    for tri,_ in tris:
        xy=lambda p:[(v[3]*size/4096,v[4]*size/4096) for v in p]
        d['all'].polygon(xy(tri),fill=255)
        below=clip(tri,lambda p:p[1]-height)
        if len(below)>2:d['navy'].polygon(xy(below),fill=255)
        stripe=clip(below,lambda p:height-.045-p[1])
        if len(stripe)>2:d['gold'].polygon(xy(stripe),fill=255)
    im=Image.new('RGB',(size,size),WHITE)
    im.paste(NAVY,(0,0),masks['navy'].filter(ImageFilter.MaxFilter(7)))
    im.paste(GOLD,(0,0),masks['gold'].filter(ImageFilter.MaxFilter(3)))
    return im

def logo_pose(tris,height,relaxed=False):
    # Fit the complete mark/caption rectangle into paint visible on BOTH sides.
    side=[t for t,s in tris if s and min(v[1] for v in t)<height and max(v[1] for v in t)>height-1.1]
    if not side:raise ValueError('No usable cab side paint')
    z0=min(v[2] for t in side for v in t);z1=max(v[2] for t in side for v in t)
    scale=160;bottom=height-1.15;w=math.ceil((z1-z0)*scale)+8;h=math.ceil(1.15*scale)+8
    masks={s:Image.new('L',(w,h)) for s in [-1,1]}
    for t,s in tris:
        if not s:continue
        ImageDraw.Draw(masks[s]).polygon([((p[2]-z0)*scale,(height-p[1])*scale) for p in t],fill=255)
    common=ImageChops.darker(*(masks[s].filter(ImageFilter.MaxFilter(3)) for s in [-1,1]))
    best=None
    for width in [1.65-i*.05 for i in range(25 if relaxed else 23)]:
        hh=width*.285;rw=round(width*scale);rh=round(hh*scale)
        for margin in ([.10,.14,.18,.22,.26,.30,.34,.40,.46,.52] if relaxed else [.10,.14,.18,.22,.26,.30,.34]):
            yy=round(margin*scale)
            for xx in range(6,w-rw-6,4):
                crop=common.crop((xx,yy,xx+rw,yy+rh));coverage=ImageStat.Stat(crop).mean[0]/255
                if coverage<.995:continue
                center=z0+(xx+rw/2)/scale
                score=width*10-margin-abs(center-(z0+z1)/2)*.25
                if best is None or score>best[0]:best=(score,center,width,height-margin,coverage)
        if best:break
    if not best and not relaxed:return logo_pose(tris,height,True)
    if not best:raise ValueError('No unobstructed logo rectangle')
    _,center,width,top,coverage=best
    return {'z_center_m':round(center,4),'width_m':round(width,4),'top_m':round(top,4),'coverage':round(coverage,6)}

def project_mark(im,tris,pose,caption):
    mark=Image.new('RGBA',(1024,292));original=Image.open(ROOT/'artwork/gtsr-logo-original.png').convert('RGBA')
    original.thumbnail((1024,207),Image.Resampling.LANCZOS);mark.alpha_composite(original,(0,0))
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',30)
    ImageDraw.Draw(mark).text((0,226),caption,font=font,fill='white')
    center,width,top=pose['z_center_m'],pose['width_m'],pose['top_m'];height=width*292/1024
    for tri,side in tris:
        if not side:continue
        poly=tri
        for fn in [lambda p:center-width/2-p[2],lambda p:p[2]-(center+width/2),lambda p:p[1]-top,lambda p:top-height-p[1]]:poly=clip(poly,fn)
        if len(poly)<3:continue
        x0=max(0,math.floor(min(p[3] for p in poly)));y0=max(0,math.floor(min(p[4] for p in poly)))
        x1=min(4096,math.ceil(max(p[3] for p in poly))+1);y1=min(4096,math.ceil(max(p[4] for p in poly))+1)
        if x1<=x0 or y1<=y0:continue
        u=[((p[2]-center)/width+.5 if side<0 else .5-(p[2]-center)/width)*1024 for p in tri]
        v=[(top-p[1])/height*292 for p in tri];uv=[(p[3],p[4]) for p in tri]
        a=solve(uv,u);b=solve(uv,v)
        if not a or not b:continue
        tile=mark.transform((x1-x0,y1-y0),Image.Transform.AFFINE,(a[0],a[1],a[2]+a[0]*x0+a[1]*y0,b[0],b[1],b[2]+b[0]*x0+b[1]*y0),Image.Resampling.BICUBIC)
        mask=Image.new('L',tile.size);ImageDraw.Draw(mask).polygon([(p[3]-x0,p[4]-y0) for p in poly],fill=255)
        tile.putalpha(ImageChops.multiply(tile.getchannel('A'),mask));im.paste(tile,(x0,y0),tile.getchannel('A'))

def caption_from_old(name):
    text=(ROOT/'work/fleet-qa/original-svg'/f'{name}.svg').read_text()
    values=re.findall(r'<text\b[^>]*>([^<]+)</text>',text)
    return next((v for v in values if 'TK-' in v),'SOLAR SUPPORT')

def roof_boxes(name):
    # Retain only the authored roof cell array; old UV bands/marks are replaced.
    stored_path=ROOT/'source/truck-fleet-calibration.json'
    stored=json.loads(stored_path.read_text()) if stored_path.exists() else {}
    if stored.get(name,{}).get('omit_roof_cells'):return []
    original_svg=ROOT/'work/fleet-qa/original-svg'/f'{name}.svg'
    if not original_svg.exists():
        stored=json.loads((ROOT/'source/truck-fleet-calibration.json').read_text())
        return stored[name].get('roof_boxes',[])
    old=ET.fromstring(original_svg.read_text())
    # Cell arrays are distinguished by rounded blue cells. Their surrounding
    # navy rectangle is kept, so they remain a discrete solar panel on white.
    children=list(old);selected=[]
    for i,e in enumerate(children):
        if e.tag.endswith('rect') and e.get('fill','').lower()=='#0d2b46':
            selected.append(e)
    if not selected:return []
    # Render original artwork, copying only cell panels above the new band is
    # deferred: no original game imagery is involved. Roof arrays are preserved
    # via their original bounding navy rectangles that contain these cells.
    boxes=[]
    for e in children:
        if not e.tag.endswith('rect') or e.get('fill','').lower()!='#051e39':continue
        x,y,w,h=[float(e.get(a,0)) for a in ['x','y','width','height']]
        if any(x<=float(c.get('x',0))<x+w and y<=float(c.get('y',0))<y+h for c in selected):boxes.append((x,y,x+w,y+h))
    return [box for box in boxes if (box[2]-box[0])*(box[3]-box[1])<2_000_000]


def retain_roof(im,name):
    original=ROOT/'work/fleet-qa/original-png'/f'{name}.png'
    if not original.exists():original=ROOT/'artwork/fleet-bases'/f'{name}.png'
    source=Image.open(original).convert('RGB')
    for box in roof_boxes(name):im.paste(source.crop(tuple(map(round,box))),tuple(map(round,box[:2])))


def export(name,im):
    base=ROOT/'artwork/fleet-bases'/f'{name}.png';base.parent.mkdir(exist_ok=True);im.save(base)
    b=base64.b64encode(base.read_bytes()).decode();text=svg(*im.size,f'<image x="0" y="0" width="{im.width}" height="{im.height}" href="data:image/png;base64,{b}"/>')
    stem=ROOT/'textures'/name;stem.with_suffix('.svg').write_text(text,encoding='utf-8',newline='\n');im.save(stem.with_suffix('.png'));stem.with_suffix('.dds').write_bytes(encode_dds(im))

def accessory_overrides(cfg, game_defs):
    """Explicit colors avoid small accessory UVs inheriting cab lettering."""
    result={}
    for key,v in cfg.items():
        vehicle=v['paint_definition'].split('/truck/')[1].split('/')[0]
        folder=game_defs/'def/vehicle/truck'/vehicle/'accessory'
        mapping={}
        for category in sorted(UPPER|LOWER):
            texture='fleet-solid-white' if category in UPPER else 'fleet-solid-navy'
            for file in (folder/category).glob('*.sii'):
                match=re.search(r'accessory_addon\w*_data\s*:\s*([^\s{]+)',file.read_text())
                if match:mapping[category+'.'+match[1].split('.')[0]]=texture
        result[v['paint_definition'].replace('/paint_job/','/paint_job/accessory/')]=mapping
        for part in v['parts']:
            category=part.get('category',part.get('locator'))
            if category in UPPER:part['texture']='fleet-solid-white'
            elif category in LOWER:part['texture']='fleet-solid-navy'
    return result


def calibrate_accessories(cfg,layouts,models,game_defs):
    overrides=accessory_overrides(cfg,game_defs);created={}
    for key,v in cfg.items():
        h=layouts[v['texture']]['stripe_height_m']
        # Attachment lookup selects the visible native variant.
        vehicle=v['paint_definition'].split('/truck/')[1].split('/')[0]
        target=overrides[v['paint_definition'].replace('/paint_job/','/paint_job/accessory/')]
        if 'gtsrh8' in v['paint_definition']:
            chassis=next(p for p in v['parts'] if p.get('wheel_root'))
            ts=list(triangles(models,chassis))
            if ts:
                if max(q[1] for t,_ in ts for q in t)<h-.045:name='fleet-solid-navy'
                else:
                    signature=hashlib.sha256(json.dumps([chassis['model'],chassis.get('variant','default'),chassis.get('look','default')]).encode()).hexdigest()[:6]
                    name='fleet_'+vehicle.replace('.','_')+'_chassis_'+signature+'_'+str(round(h*1000))
                    if name not in created:
                        export(name,colors(ts,h,1024));created[name]={'model':chassis['model'],'variant':chassis.get('variant','default'),'look':chassis.get('look','default'),'stripe_height_m':h,'paint_uv_alias':'_TEXCOORD1','kind':'heavy chassis'}
                text=(game_defs/'def/vehicle/truck'/vehicle/'chassis'/(v['chassis_id']+'.sii')).read_text()
                short=re.search(r'accessory_chassis_data\s*:\s*([^\s{]+)',text)[1].split('.')[0]
                chassis['accessory_id']='chassis.'+short;chassis['texture']=name
        for p in v['parts']:
            cat=p.get('category',p.get('locator'))
            if not cat or cat in UPPER|LOWER or cat=='cab_door' and p['texture']==v['texture']:continue
            mount=attachment(models,v,p)
            ts=list(triangles(models,p,mount))
            if not ts:continue
            low=min(q[1] for t,_ in ts for q in t);high=max(q[1] for t,_ in ts for q in t)
            if high<h-.045:name='fleet-solid-navy'
            elif low>h:name='fleet-solid-white'
            else:
                signature=hashlib.sha256(json.dumps([p['model'],p.get('variant','default'),p.get('look','default')]).encode()).hexdigest()[:6]
                name='fleet_'+vehicle.replace('.','_')+'_'+cat+'_'+signature+'_'+str(round(h*1000))
                if name not in created:
                    export(name,colors(ts,h,1024));created[name]={'model':p['model'],'variant':p.get('variant','default'),'look':p.get('look','default'),'stripe_height_m':h,'paint_uv_alias':'_TEXCOORD1'}
            p['texture']=name
            for file in (game_defs/'def/vehicle/truck'/vehicle/'accessory'/cat).glob('*.sii'):
                text=file.read_text();model=re.search(r'exterior_model:\s*"([^"]+)"',text);ident=re.search(r'accessory_addon\w*_data\s*:\s*([^\s{]+)',text)
                if model and ident and model[1].lstrip('/').replace('.pmd','.pim')==p['model']:target[cat+'.'+ident[1].split('.')[0]]=name
        for part in v['parts']:
            if part.get('accessory_id'):target[part['accessory_id']]=part['texture']
        dump(ROOT/'source/truck-fleet-accessories.json',overrides)
        dump(ROOT/'source/truck-fleet-accessory-calibration.json',created)
        dump(ROOT/'source/blender-fleet-vehicles.json',cfg)
        print('Accessory calibration',key,flush=True)
    return overrides,created


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--calibrate',action='store_true');ap.add_argument('--models',type=Path,default=ROOT/'work/panel-refinement/converted');ap.add_argument('--game-defs',type=Path,default=ROOT/'work/fleet-qa/game');ap.add_argument('--select',action='append');ap.add_argument('--reuse-bases',action='store_true');ap.add_argument('--accessories',action='store_true');ap.add_argument('--package-only',action='store_true');ap.add_argument('--package',action='store_true');a=ap.parse_args()
    cfg=json.loads((ROOT/'source/blender-fleet-vehicles.json').read_text());bands={}
    layout_path=ROOT/'source/truck-fleet-calibration.json';layouts=json.loads(layout_path.read_text()) if layout_path.exists() else {}
    done=set()
    for key,v in cfg.items():
        name=v['texture']
        if a.package_only:done.add(name);continue
        if a.accessories:continue
        if name in done or a.select and name not in a.select:continue
        done.add(name)
        if a.calibrate:
            ts=list(triangles(a.models,v['parts'][0]))
            for part in v['parts']:
                if part.get('category',part.get('locator'))=='cab_door' and part['texture']==name:ts.extend(triangles(a.models,part,attachment(a.models,v,part)))
            height=layouts[name]['stripe_height_m'] if name in layouts else json.loads((ROOT/'work/fleet-qa/bands.json').read_text())[name]['height']
            vehicle=key.split('--')[0]
            if vehicle in ['iveco-stralis','iveco-hiway']:height=2.0
            if vehicle=='iveco-sway':height=2.13
            if vehicle=='renault-premium':height=2.06
            pose=logo_pose(ts,height)
            if layouts.get(name,{}).get('logo_manual'):pose=dict(layouts[name]['logo_manual'])
            offset=layouts.get(name,{}).get('logo_offset_m',[0,0])
            pose['z_center_m']=round(pose['z_center_m']+offset[0],4);pose['top_m']=round(pose['top_m']+offset[1],4)
            if any(offset) and 'coverage' in pose:pose['fit_coverage_before_offset']=pose.pop('coverage')
            caption=layouts[name]['caption'] if name in layouts else caption_from_old(name)
            if a.reuse_bases and (ROOT/'artwork/fleet-bases'/f'{name}.png').exists():im=None
            else:
                im=colors(ts,height);retain_roof(im,name);project_mark(im,ts,pose,caption)
            manual=layouts.get(name,{}).get('logo_manual')
            layouts[name]={**layouts.get(name,{}),'logo_manual':manual,'roof_boxes':roof_boxes(name),'logo_offset_m':offset,'stripe_height_m':height,'stripe_width_m':.045,'logo':pose,'caption':caption,'paint_uv_alias':'_TEXCOORD1','model':v['main'],'variant':v['parts'][0].get('variant','default')}
        else:im=Image.open(ROOT/'artwork/fleet-bases'/f'{name}.png').convert('RGB')
        if im is not None:export(name,im)
        dump(layout_path,layouts)
        print('Built',name,layouts.get(name,{}).get('logo'),flush=True)
    dump(layout_path,layouts)
    if a.accessories:
        overrides,created=calibrate_accessories(cfg,layouts,a.models,a.game_defs)
        dump(ROOT/'source/truck-fleet-accessories.json',overrides)
        dump(ROOT/'source/truck-fleet-accessory-calibration.json',created)
        dump(ROOT/'source/blender-fleet-vehicles.json',cfg)
    if a.package or a.package_only:
        overrides=json.loads((ROOT/'source/truck-fleet-accessories.json').read_text())
        dump(ROOT/'source/truck-fleet-accessories.json',overrides)
        dump(ROOT/'source/blender-fleet-vehicles.json',cfg)
        for name,color in [('fleet-solid-white',WHITE),('fleet-solid-navy',NAVY)]:export(name,Image.new('RGB',(64,64),color))
        module=ROOT/'mods'/RELEASE['modules']['trucks'];replacement={}
        with zipfile.ZipFile(module) as z:
            for member in z.namelist():
                name=Path(member).stem
                if member.endswith('.dds') and name in done:replacement[member]=(ROOT/'textures'/f'{name}.dds').read_bytes()
                if member in overrides:
                    mapping=assignments(z.read(member).decode());mapping.update(overrides[member]);replacement[member]=accessory_text(mapping).encode()
        with zipfile.ZipFile(module) as z:members=set(z.namelist())
        additions={n:accessory_text(mapping).encode() for n,mapping in overrides.items() if n not in members}
        aux=json.loads((ROOT/'source/truck-fleet-accessory-calibration.json').read_text())
        for name in ['fleet-solid-white','fleet-solid-navy']+list(aux):
            additions['gtsr_solar/'+name+'.dds']=(ROOT/'textures'/f'{name}.dds').read_bytes()
            additions['gtsr_solar/'+name+'.tobj']=tobj('gtsr_solar/'+name+'.dds')
        package(module,module,replacement,additions,set(),VERSION,f'Solar Circuit trucks {VERSION}: Blender-calibrated fleet panel stripes and side marks. Use painted accessory options. FH6 Aero XL Van Leer retained. Blender uses approximate SCS materials; native ETS2 confirmation remains useful.\n')

if __name__=='__main__':main()
