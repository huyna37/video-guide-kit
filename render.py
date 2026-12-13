"""Render a local, narrated training film. Run from the workspace root."""
from pathlib import Path
import os,sys,json,subprocess as sp,math,hashlib
if os.name=='nt':
 import ctypes
 k=ctypes.windll.kernel32
 handle=ctypes.c_void_p(-1)
 k.SetPriorityClass(handle,64)
 k.SetProcessAffinityMask(handle,3)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from PIL import Image,ImageDraw,ImageFont
import numpy as np,soundfile as sf
base=Path.cwd()
work=Path(sys.argv[1]).resolve()
cfg=json.loads((work/'project.json').read_text(encoding='utf-8-sig'))
src=base/cfg['source']
out=work.parent/cfg['slug']
ff=base/'tools/ffmpeg/ffmpeg.exe'
os.chdir(work)
def run(*a):
 sp.run([ff,'-nostdin','-v','error','-y','-filter_threads','1','-threads','2',*map(str,a)],check=True,creationflags=0x40 if os.name=='nt' else 0)
def stamp(t,ass=False):
 n=round(t*(100 if ass else 1000))
 s,frac=divmod(n,100 if ass else 1000)
 return f'{s//3600:02}:{s//60%60:02}:{s%60:02}'+(f'.{frac:02}' if ass else f',{frac:03}')
def wrap(t,lim):
 if len(t)<=lim:return t
 words=t.split()
 def score(i):
  left=' '.join(words[:i])
  return abs(len(left)-len(t)/2)-(9 if left.endswith((',', '.')) else 0)+(6 if words[i-1].lower() in ['của','và','tại','để','với','các','từ','trên','chọn','vào','một'] else 0)
 i=min(range(1,len(words)),key=score)
 return ' '.join(words[:i])+'\n'+' '.join(words[i:])
chap=[]; rows=[]
breaks=json.loads(Path('breaks.json').read_text(encoding='utf-8-sig')) if Path('breaks.json').is_file() else {}
for line in Path('timeline.txt').read_text(encoding='utf-8-sig').splitlines():
 if line.startswith('#'):chap.append(line[1:])
 elif '|' in line:
  data,t=line.split('|',1)
  n,a,b=data.split()
  rows.append((len(chap),n,float(a),float(b),t))
# Animated headings and a fixed caption area outside the footage.
ass=r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Segoe UI,49,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
def label(a,b,style,t):
 global ass
 ass+='Dialogue: 0,'+stamp(a,True)+','+stamp(b,True)+',Main,,0,0,0,,{'+style+'}'+t.replace('\n',r'\N')+'\n'
mint=r'\c&HD5E469&'
def card(i,title,sub):
 x,y=np.meshgrid(np.linspace(0,1,960),np.linspace(0,1,540))
 g=np.exp(-((x-.83)**2*13+(y-.4)**2*6))
 im=Image.fromarray(np.stack([8+3*g,26+48*g,48+58*g],2).astype('uint8')).resize((1920,1080))
 dr=ImageDraw.Draw(im)
 for radius in range(200,640,46):
  dr.arc((1640-radius,488-radius,1640+radius,488+radius),95,268,'#226580',width=2)
 for j in range(8):
  dr.rounded_rectangle((1450+42*j,340,1470+42*j,640),9,fill=('#5ADDD3' if j%3==0 else '#357894'))
 dr.rectangle((130,315,244,323),fill='#69E4D5')
 im.save(f'card{i}.png')
def voice(i):
 x,sr=sf.read(f'v{i}.wav')
 if x.ndim==2:x=x.mean(1)
 assert sr==48000 and x.std()>1e-5
 active=np.flatnonzero(abs(x)>.014*max(abs(x)))
 x=x[max(0,active[0]-4000):active[-1]+6000]
 return x*min(.8/max(abs(x)),.085/x.std())
cursor=0; pieces=[]; subs=[]; chapters=[]; events=[]
audio=sf.SoundFile('narration.wav','w',48000,1,subtype='PCM_16')
for i,(c,n,a,b,t) in enumerate(rows):
 first=i==0 or c!=rows[i-1][0]
 last=i==len(rows)-1 or c!=rows[i+1][0]
 if first: chapters.append((cursor/30,chap[c-1]))
 x=voice(i)
 speech=len(x)/48000
 lead=.42 if first or n=='0' else .22
 duration=max(speech+lead+(.92 if n=='0' else .46),(b-a)*.82,len(t)/18)
 frames=math.ceil(duration*30)
 length=frames/30
 start=cursor/30
 stop=start+length
 cursor+=frames
 audio.write(np.pad(x,(round(lead*48000),frames*1600-len(x)-round(lead*48000))))
 title=chap[c-1]
 portrait=n in cfg['portrait']
 caption=wrap(t,52)
 if str(i) in breaks:
  at=t.index(breaks[str(i)])+len(breaks[str(i)])
  caption=t[:at]+'\n'+t[at:].strip()
 subs.append(f'{i+1}\n{stamp(start+lead-.08)} --> {stamp(stop-.10)}\n{caption}\n\n')
 label(start+lead-.08,stop-.10,r'\pos(960,1005)\fad(75,80)\fs48',caption)
 if n=='0' or str(i) in cfg.get('cards',{}):
  card(i,title,t)
  head,main,detail=cfg['opening' if i==0 else 'closing'] if n=='0' else cfg['cards'][str(i)]
  n='0'
  label(start,stop,r'\an4\move(88,390,130,390,0,550)\fs38\b1\fad(320,230)'+mint,head)
  label(start,stop,r'\an4\move(130,521,130,490,50,650)\fs110\b1\fad(430,230)',main)
  label(start,stop,r'\an4\pos(134,607)\fs49\fad(650,230)',detail)
 elif portrait:
  main,detail=cfg['portrait'][n]
  label(start,stop,r'\an4\pos(170,332)\fs36\b1'+mint,cfg['brand'].upper())
  label(start,stop,r'\an4\pos(165,436)\fs85\b1',main)
  label(start,stop,r'\an4\pos(170,563)\fs44',detail)
 if first and i:
  heading=f'{c:02}   /   {title}'
  width=round(ImageFont.truetype('segoeuib.ttf',38).getlength(heading))+56
  fx=r'\fad(160,300)'
  until=start+min(3.7,length)
  label(start,until,fx+r'\an7\move(80,45,128,45,0,350)\p1\c&H311B09&',f'm 0 0 l {width} 0 {width} 74 0 74')
  label(start,until,fx+r'\an7\move(80,45,128,45,0,350)\p1'+mint,'m 0 0 l 8 0 8 74 0 74')
  label(start,until,fx+r'\an4\move(106,82,154,82,0,350)\fs44\b1',heading)
 events.append((start,stop))
 pieces.append((i,n,a,b,frames,portrait,first,last))
audio.close()
out.with_suffix('.srt').write_text(''.join(subs),encoding='utf-8-sig')
for j,(a,title) in enumerate(chapters):
 b=chapters[j+1][0] if j+1<len(chapters) else cursor/30
 label(a,b,r'\an7\pos(0,936)\p1'+mint,f'm 0 0 l {round(1920*(j+1)/len(chapters))} 0 {round(1920*(j+1)/len(chapters))} 5 0 5')
 label(a,b,r'\pos(63,468)\frz90\fs30\b1'+mint,f'{j+1:02}    /    {title.upper()}')
Path('film.ass').write_text(ass,encoding='utf8')
Path('chapters.ffmeta').write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a*1000)}\nEND={round((chapters[j+1][0] if j+1<len(chapters) else cursor/30)*1000)}\ntitle={title}\n' for j,(a,title) in enumerate(chapters)),encoding='utf8')
print('Duration',cursor/30,'seconds',chapters,flush=True)
enc=['-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-g','60','-bf','0']
paths=[]
for i,n,a,b,frames,portrait,first,last in pieces:
 duration=frames/30
 if n=='0':
  args=['-loop','1','-framerate','30','-i',f'card{i}.png']
  vf='format=yuv420p'
 else:
  file=src/cfg['pattern'].format(id=n)
  offset=a
  for proxy in cfg.get('proxies',[]):
   if n==proxy[0] and a>=proxy[1] and b<=proxy[2]:
    file=base/proxy[3];offset=a-proxy[4];break
  args=['-ss',offset,'-t',b-a,'-i',file]
  pos='1150' if portrait else '128'
  vf=f'setpts=(PTS-STARTPTS)*{duration/(b-a):.7f},fps=30,scale={526 if portrait else 1664}:936:flags=bicubic,format=yuv420p,pad=1920:1080:{pos}:0:color=0x091B31,setsar=1'
 vf+=',drawbox=x=0:y=936:w=1920:h=144:c=0x091B31:t=fill,tpad=stop_mode=clone:stop_duration=1'
 if first:vf+=',fade=in:d=0.24:color=0x091B31'
 if last:vf+=f',fade=out:st={duration-.25}:d=0.25:color=0x091B31'
 vf+=f',setpts=PTS+{events[i][0]:.8f}/TB,ass=film.ass,setpts=PTS-STARTPTS'
 name=f'part{i:03}.mp4'
 paths.append("file '"+name+"'")
 source_stamp=Path(args[-1]).stat().st_mtime_ns
 key=hashlib.sha256((str(args)+vf+str(frames)+ass+str(source_stamp)+str(enc)).encode()).hexdigest()
 marker=Path(name+'.key')
 if not marker.exists() or marker.read_text()!=key or not Path(name).exists():
  run(*args,'-map','0:v:0','-an','-vf',vf,'-frames:v',frames,'-r',30,*enc,'pending.mp4')
  Path('pending.mp4').replace(name)
  marker.write_text(key)
 print(i+1,len(rows),flush=True)
Path('concat.txt').write_text('\n'.join(paths))
run('-f','concat','-safe',0,'-i','concat.txt','-i','narration.wav','-i','chapters.ffmeta','-map','0:v','-map','1:a','-map_chapters',2,'-c:v','copy','-af','highpass=f=65,loudnorm=I=-16:TP=-1.6:LRA=9','-c:a','aac','-ar',48000,'-b:a','160k','-movflags','+faststart',out.with_suffix('.mp4'))
print(out,flush=True)
