"""Pack renders as WebP: python pack.py OUT [role ...]"""
import sys,os
from PIL import Image
import numpy as np
D=sys.argv[1];ROLES=sys.argv[2:] or ['qb','runner','defender']
SMALL={'defender':(400,600)}   # shown only on an award card
def fit(im,r,how):return im.resize(SMALL[r],how) if r in SMALL else im
for r in ROLES:
    h=fit(Image.open(f'f-{r}-beauty.png').convert('RGBA'),r,Image.LANCZOS);h.save(f'{D}/{r}-hero.webp',quality=80,alpha_quality=90,method=6)
    a=np.asarray(h)[...,3]>0
    for n,m in(('mask','m1'),('detail','m3')):
        x=np.asarray(fit(Image.open(f'f-{r}-{m}.png').convert('RGB'),r,Image.BOX)).copy();x[~a]=0;x[x<6]=0;x=np.where(x>=250,255,(x//17)*17).astype('uint8')
        Image.fromarray(x).save(f'{D}/{r}-{n}.webp',lossless=True,method=6,quality=100)
    # chart values are coordinates, so they are picked, never blended
    x=np.asarray(fit(Image.open(f'f-{r}-m2.png').convert('RGB'),r,Image.NEAREST)).copy();x[~a]=0;Image.fromarray(x).save(f'{D}/{r}-chart.webp',lossless=True,method=6,quality=100)
tot=0
for f in sorted(os.listdir(D)):
    if f.split('-')[0] in ROLES:n=os.path.getsize(f'{D}/{f}');tot+=n;print(f,n)
print('total',tot)
