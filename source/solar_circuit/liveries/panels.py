"""Compose current panel artwork from authored bases and proportional marks."""
import base64
from PIL import Image
from ..paths import ROOT
from ..svg import svg,logo,label

def image_base(name):
    p=ROOT/'artwork/panel-bases'/f'{name}.png';im=Image.open(p)
    b=base64.b64encode(p.read_bytes()).decode()
    return im.size,f'<image x="0" y="0" width="{im.width}" height="{im.height}" href="data:image/png;base64,{b}"/>'

def opposite(content):return '<g transform="translate(0 4096) scale(1 -1)">'+content+'</g>'

def fh6_art(name,layout):
    size,body=image_base(name)
    for x,y,width in layout['logos']:
        body+=logo(x,y,width)+label(x,layout['label_y'],layout['label'],29)
    return svg(*size,body)
