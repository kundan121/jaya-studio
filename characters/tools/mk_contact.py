import sys,glob,os
from PIL import Image, ImageDraw
for who in ('hollis','mosh'):
    fs=sorted(glob.glob(rf'D:\youtube_channel\characters\{who}\concepts_painterly\*.png'))
    W,H=232,288
    for part in range(2):
        sub=fs[part*25:(part+1)*25]
        sh=Image.new('RGB',(W*5,H*5),'white')
        for i,f in enumerate(sub):
            im=Image.open(f).convert('RGB').resize((W,H))
            ImageDraw.Draw(im).text((6,6),f"c{part*25+i:02d}",fill='red')
            sh.paste(im,((i%5)*W,(i//5)*H))
        sh.save(rf'D:\youtube_channel\characters\{who}\contact_painterly_{part+1}.jpg',quality=85)
