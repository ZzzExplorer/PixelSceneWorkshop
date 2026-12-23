from pathlib import Path
from PIL import Image,ImageDraw
import xml.etree.ElementTree as E,random
P=Path('.');A=P/'assets/campus/monastery_school';A.mkdir(exist_ok=True)
for n,base,edge,hi in [('floor_gray','#9da39a','#858f86','#b0b5a8'),('floor_sand','#c4b999','#a99f83','#d1c6a5')]:
 rng=random.Random(64 if n=='floor_gray' else 96);im=Image.new('RGBA',(16,16),base);d=ImageDraw.Draw(im);d.line((0,0,15,0),fill=edge);d.line((0,0,0,15),fill=edge);d.line((1,1,15,1),fill=hi)
 for i in range(24):d.point((rng.randrange(2,15),rng.randrange(3,15)),fill=rng.choice([edge,hi,base]))
 im.save(A/(n+'.png'))
ts=E.Element('tileset',{'version':'1.10','tiledversion':'1.10.2','name':'monastery_school','tilewidth':'16','tileheight':'16','tilecount':'2','columns':'0','objectalignment':'bottomleft'})
for i,n in enumerate(('floor_gray','floor_sand')):
 tile=E.SubElement(ts,'tile',{'id':str(i)});E.SubElement(tile,'image',{'source':'../../assets/campus/monastery_school/'+n+'.png','width':'16','height':'16'})
E.indent(ts,space=' ');E.ElementTree(ts).write(P/'tiled/tilesets/monastery_school.tsx',encoding='utf-8',xml_declaration=True)
files=[P/'tiled/maps/New_cafeteria.tmx']+sorted((P/'tiled/maps').glob('New_classroom*.tmx'))
for p in files:
 t=E.parse(p);r=t.getroot();w=int(r.get('width'));h=int(r.get('height'));r.insert(list(r).index(r.find('layer')),E.Element('tileset',{'firstgid':'700','source':'../tilesets/monastery_school.tsx'}));floor=[0]*(w*h);walls=[0]*(w*h)
 for y in range(3,h):
  for x in range(w):floor[y*w+x]=701 if p.stem=='New_cafeteria' and y>=10 else 700
 for x in range(0,w,3):walls[2*w+x]=486
 for y in range(3,h-1):walls[y*w]=483;walls[y*w+w-1]=484
 for x in range(w):
  if x not in range(12,16):walls[(h-1)*w+x]=485
 for layer,a in [(r.find("layer[@name='Floor']"),floor),(r.find("layer[@name='Walls']"),walls)]:layer.find('data').text='\n'+',\n'.join(','.join(str(x) for x in a[y*w:(y+1)*w]) for y in range(h))+'\n'
 E.indent(t,space=' ');t.write(p,encoding='utf-8',xml_declaration=True)
