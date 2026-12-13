import sys
from PIL import Image, ImageDraw
d=r'D:\youtube_channel\characters\style_test'
for who in ('hollis','mosh'):
    W,H=464,576; sheet=Image.new('RGB',(W*4,H*2+0),'white')
    for c,s in enumerate(['A_flat90s','B_modern2D','C_painterly','D_stylised3D']):
        for r,seed in enumerate((1111,2222)):
            im=Image.open(rf'{d}\{who}_{s}_s{seed}.png').convert('RGB').resize((W,H))
            ImageDraw.Draw(im).text((8,8),s,fill='black'); sheet.paste(im,(c*W,r*H))
    sheet.save(rf'{d}\{who}_style_sheet.jpg',quality=88)
