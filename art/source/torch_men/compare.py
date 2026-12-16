from PIL import Image,ImageDraw,ImageFont
g=Image.open('D:/Phoenix/nix-code/games/firebird-ue/docs/evidence/look-target/golden-day.jpg').convert('RGB').crop((55,95,455,690)); H=1200
a=[(g.resize((int(400*H/595),H),3),'YOUR PICTURE (the goal)'),(Image.open('hero-torch.png').convert('RGB'),'NEW: torch man'),(Image.open('hero-rifle.png').convert('RGB'),'NEW: rifleman')]
s=Image.new('RGB',(sum(i.width for i,_ in a)+32,H+64),(20,16,13)); d=ImageDraw.Draw(s); f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',34); x=0
for i,t in a: s.paste(i,(x,64)); d.text((x+16,10),t,font=f,fill=(240,215,170)); x+=i.width+16
s.save('D:/Phoenix/nix-code/games/firebird-ue/docs/evidence/look-target/torch-men-v1.jpg',quality=90); s.save('hero.jpg',quality=90)
