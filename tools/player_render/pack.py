import sys,os
from PIL import Image
import numpy as np
D=sys.argv[1]
for r in('qb','runner'):
    h=Image.open(f'f-{r}-beauty.png').convert('RGBA');h.save(f'{D}/{r}-hero.webp',quality=80,alpha_quality=90,method=6)
    a=np.asarray(h)[...,3]>0
    for n,m in(('mask','m1'),('detail','m3')):
        x=np.asarray(Image.open(f'f-{r}-{m}.png').convert('RGB')).copy();x[~a]=0;x[x<6]=0;x=np.where(x>=250,255,(x//17)*17).astype('uint8')
        Image.fromarray(x).save(f'{D}/{r}-{n}.webp',lossless=True,method=6,quality=100)
    x=np.asarray(Image.open(f'f-{r}-m2.png').convert('RGB')).copy();x[~a]=0;Image.fromarray(x).save(f'{D}/{r}-chart.webp',lossless=True,method=6,quality=100)
tot=0
for f in sorted(os.listdir(D)):
    if f.split('-')[0] in('qb','runner'):n=os.path.getsize(f'{D}/{f}');tot+=n;print(f,n)
print('total',tot)
