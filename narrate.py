"""Generate a separate take per cue, with text-sensitive caching."""
from pathlib import Path
import os,sys,json,hashlib
if os.name=='nt':
 import ctypes
 h=ctypes.c_void_p(-1)
 ctypes.windll.kernel32.SetPriorityClass(h,64)
 ctypes.windll.kernel32.SetProcessAffinityMask(h,3)
os.environ.update(HF_HOME=str(Path.cwd()/'tools/voice-tts/model-cache'),HF_HUB_OFFLINE='0' if '--setup' in sys.argv else '1',HF_HUB_DISABLE_TELEMETRY='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1')
import numpy as np
from vieneu import Vieneu
p=Path(sys.argv[1]).resolve()
cfg=json.loads((p/'project.json').read_text(encoding='utf-8-sig'))
voice=cfg.get('voice','Thái Sơn')
tts=Vieneu(backend='onnx')
for i,l in enumerate(l for l in (p/'timeline.txt').read_text(encoding='utf-8-sig').splitlines() if '|' in l):
 t=l.split('|',1)[1].strip()
 for a,b in cfg.get('pronunciation',{}).items():t=t.replace(a,b)
 key=hashlib.sha256((voice+'\n'+t).encode()).hexdigest()
 f=p/f'v{i}.wav'
 marker=f.with_suffix('.sha256')
 if not f.exists() or not marker.exists() or marker.read_text()!=key:
  np.random.seed(415+i)
  y=tts.infer(t,voice=voice,temperature=.68,max_new_frames=500)
  tts.save(y,str(f))
  marker.write_text(key)
 print(i,voice,t,flush=True)
