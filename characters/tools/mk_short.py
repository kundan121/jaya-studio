from PIL import Image, ImageDraw
import glob
sel={'hollis':[10,13,36],'mosh':[35,12,14]}
for who,ids in sel.items():
    fs=sorted(glob.glob(rf'D:\youtube_channel\characters\{who}\concepts_painterly\*.png'))
    W,H=464,576; sh=Image.new('RGB',(W*3,H),'white')
    for i,c in enumerate(ids):
        im=Image.open(fs[c]).convert('RGB').resize((W,H))
        ImageDraw.Draw(im).text((8,8),f"{'ABC'[i]} (c{c:02d})",fill='red'); sh.paste(im,(i*W,0))
    sh.save(rf'D:\youtube_channel\characters\{who}\shortlist_painterly.jpg',quality=88)
