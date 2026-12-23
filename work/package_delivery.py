from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import zipfile,xml.etree.ElementTree as E,shutil
P=Path('.').resolve();out=Path(r'C:\Users\Sirai\Documents\Codex\2026-12-18\c-users-sirai-desktop-pixel-pixelsceneworkshop\outputs');maps=sorted((P/'tiled/maps').glob('New*.tmx'));files=set(maps)
for m in maps:
 for ts in E.parse(m).getroot().findall('tileset'):
  if not ts.get('source'):continue
  t=(m.parent/ts.get('source')).resolve();files.add(t)
  for img in E.parse(t).getroot().iter('image'):
   if img.get('source'):files.add((t.parent/img.get('source')).resolve())
for d in ('reports/new_maps_preview','reports/new_maps_comparison','reports/monastery_reference'):
 for p in (P/d).glob('*.png'):
  if d.endswith('preview') and p.stem not in {m.stem for m in maps}:continue
  files.add(p)
for f in ('tools/export_scene.py','reports/monastery_delivery.md','preview/monastery.html','preview/monastery.js','preview/monastery_scenes.json','assets/animation/anim_idle_anim.png','start_monastery_preview.bat','tools/validate_monastery_maps.py','tools/render_monastery_maps.py'):files.add(P/f)
files.update((P/'tools/psp').glob('*.py'))
for folder in (P/'exports').glob('New_*'):
 if folder.is_dir(): files.update(f for f in folder.rglob('*') if f.is_file())
archive=out/'远山修道院_地图交付.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in sorted(files):
  if not p.is_file():raise FileNotFoundError(p)
  z.write(p,p.relative_to(P).as_posix())
print('package',len(files),archive.stat().st_size)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21);labels=[('中央花园','New_garden'),('宿舍','New_dormitory'),('大礼堂','New_grand_auditorium'),('教学楼大厅','New_school_center'),('教学楼走廊','New_school_building'),('教室','New_classroom'),('办公室','New_office'),('礼拜堂','New_hall'),('食堂','New_cafeteria'),('宿舍走廊','New_corridor'),('后花园','New_rear_garden'),('正门','New_main_gate')]
canvas=Image.new('RGB',(1200,870),'#202b28');d=ImageDraw.Draw(canvas)
for i,(label,name) in enumerate(labels):
 x=(i%3)*400;y=(i//3)*217;d.text((x+12,y+4),label,font=font,fill='#f1e7cf');im=Image.open(P/f'reports/new_maps_preview/{name}.png').convert('RGB');im=ImageOps.contain(im,(382,178),Image.Resampling.NEAREST);canvas.paste(im,(x+(400-im.width)//2,y+34+(178-im.height)//2))
canvas.save(out/'远山修道院_场景总览.png');shutil.copy2(P/'reports/monastery_delivery.md',out/'地图交付说明.md')
