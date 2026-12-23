from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps
P=Path('.');maps=P/'tiled/maps';out=P/'reports/new_maps_preview';out.mkdir(parents=True,exist_ok=True);compare=P/'reports/new_maps_comparison';compare.mkdir(parents=True,exist_ok=True)
refs={'New_garden':'754c4ab6-5417-44e3-8ea5-5df35d41628f','New_dormitory':'7fef3c19-0ace-4e5d-b0c7-5e4578a75c1a','New_grand_auditorium':'287cb551-8d1f-4390-8d02-9b174098536a','New_school_center':'1467ea3f-8cc3-43dd-9897-7e712618ca7f','New_school_building':'198c726c-fea4-4b59-b2ec-e3e4f2104923','New_corridor':'198c726c-fea4-4b59-b2ec-e3e4f2104923','New_classroom':'89ea61bb-e116-4b4f-b32c-aae63aa0e5ce','New_office':'fc5ad3de-b617-42c4-869a-694c8dfc8928','New_hall':'1b4d2a3c-c932-46cc-893f-e634fa10d29a','New_cafeteria':'dafe6f93-0588-44e5-9af5-702a9e03d7fe'}
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for f in sorted(maps.glob('New*.tmx')):
 imfile=out/(f.stem+'.png');res=subprocess.run([r'C:\Program Files\Tiled\tmxrasterizer.exe',str(f),str(imfile)],capture_output=True,text=True)
 if res.returncode or not imfile.exists():raise RuntimeError(f'{f}: {res.stderr}')
 key='New_dormitory' if f.stem.startswith('New_dormitory_') else 'New_classroom' if f.stem.startswith('New_classroom_') else f.stem
 frame=Image.new('RGB',(1280,410),'#252c2b');draw=ImageDraw.Draw(frame);draw.text((16,9),'参考图',font=font,fill='#f3eee0');draw.text((656,9),'Tiled 实际渲染：'+f.stem,font=font,fill='#f3eee0')
 if key in refs:
  ref=Image.open(P/'reports/monastery_reference'/('codex-clipboard-'+refs[key]+'.png')).convert('RGB');ref=ImageOps.contain(ref,(620,360),Image.Resampling.NEAREST);frame.paste(ref,((640-ref.width)//2,40+(360-ref.height)//2))
 else:draw.text((170,200),'此场景没有指定参考截图',font=font,fill='#bbbbaa')
 actual=Image.open(imfile).convert('RGB');actual=ImageOps.contain(actual,(620,360),Image.Resampling.NEAREST);frame.paste(actual,(640+(640-actual.width)//2,40+(360-actual.height)//2));frame.save(compare/(f.stem+'_compare.png'))
 print(f.stem,imfile.stat().st_size)
