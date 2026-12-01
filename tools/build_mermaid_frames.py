"""Derive playback assets from unmodified Grok video. Never edits reference PNGs."""
import sys, os, json, hashlib, argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'media-deps'))
import cv2
import numpy as np
from PIL import Image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True,help='Folder containing Grok green/black_mermaid_15s_silent.mp4')
parser.add_argument('--output',type=Path,required=True,help='Output directory; keep original reference PNGs separate')
args=parser.parse_args()
SRC=args.input
OUT=args.output
OUT.mkdir(parents=True,exist_ok=True)

def matte(rgb,kind):
    c=rgb.astype(np.float32)
    r,g,b=c[:,:,0],c[:,:,1],c[:,:,2]
    # Blue backdrop is highly saturated and blue-dominant; silver/pink fins
    # and green hair are outside this chroma distribution.
    blue=np.clip((b-1.23*g-2)/7,0,1)
    low_red=np.clip((.65*g-r-2)/8,0,1)
    alpha=1-blue*low_red
    alpha[:106]=0;alpha[599:]=0;alpha[:,:192]=0;alpha[:,1088:]=0
    if kind=='green':
        # Preserve opaque torso/clothing even where its dark teal shadows
        # overlap the background hue. Optical tracking moves this mask below.
        p=np.array([[390,311],[429,310],[470,332],[487,371],[520,385],
                    [505,414],[441,411],[414,391],[376,380],[368,362]],np.int32)
        protected=np.zeros(alpha.shape,np.uint8)
        cv2.fillPoly(protected,[p],255)
        alpha=np.maximum(alpha,protected/255)
    alpha=np.round(np.clip(alpha,0,1)*255).astype(np.uint8)
    return np.dstack((rgb,alpha))

def main():
  results=[]
  for kind in ['green','black']:
    video=SRC/f'{kind}_mermaid_15s_silent.mp4'
    cap=cv2.VideoCapture(str(video)); fps=cap.get(cv2.CAP_PROP_FPS)
    frames=[];i=0
    while True:
      ok,bgr=cap.read()
      if not ok:break
      if i%2==0 and len(frames)<180:
        rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        rgba=matte(rgb,kind)
        # Same fixed crop for every frame, retaining the original proportions.
        if len(frames) in [0,30,60,90,120,150,179]:
          f=Image.fromarray(rgba)
          bg=Image.new('RGBA',f.size,(235,40,185,255));bg.alpha_composite(f)
          bg.convert('RGB').save(OUT/f'{kind}-check-{len(frames)}.jpg')
        frames.append(Image.fromarray(rgba).resize((480,264),Image.Resampling.LANCZOS))
      i+=1
    cap.release()
    # Flow-compensated interpolation across the seam, rather than a double-
    # exposed dissolve. Six extra frames retain the whole 15-second take.
    a=np.array(frames[-1]);b=np.array(frames[0]);h,w=a.shape[:2]
    gray_a=cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2GRAY)
    gray_b=cv2.cvtColor(b[:,:,:3],cv2.COLOR_RGB2GRAY)
    flow=cv2.calcOpticalFlowFarneback(gray_a,gray_b,None,.5,4,25,4,7,1.5,0)
    back=cv2.calcOpticalFlowFarneback(gray_b,gray_a,None,.5,4,25,4,7,1.5,0)
    xx,yy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    for n in range(1,7):
      t=n/7
      left=cv2.remap(a,xx-flow[:,:,0]*t,yy-flow[:,:,1]*t,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT).astype(np.float32)/255
      right=cv2.remap(b,xx-back[:,:,0]*(1-t),yy-back[:,:,1]*(1-t),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT).astype(np.float32)/255
      la=left[:,:,3:4];ra=right[:,:,3:4]
      alpha=la*(1-t)+ra*t
      rgb=(left[:,:,:3]*la*(1-t)+right[:,:,:3]*ra*t)/np.maximum(alpha,1e-6)
      frames.append(Image.fromarray(np.round(np.clip(np.concatenate((rgb,alpha),axis=2),0,1)*255).astype(np.uint8)))
    sheets=[]
    for page in range((len(frames)+47)//48):
      atlas=Image.new('RGBA',(480*8,264*6))
      for k,f in enumerate(frames[page*48:(page+1)*48]):atlas.paste(f,((k%8)*480,(k//8)*264))
      name=f'{kind}-swim-{page}.png';atlas.save(OUT/name,optimize=True);sheets.append(name)
    frames[0].save(OUT/f'{kind}-poster.png')
    frames[0].save(OUT/f'{kind}-preview.webp',save_all=True,append_images=frames[1:],duration=15000//len(frames),loop=0,quality=85,method=4)
    result={'kind':kind,'source':str(video),'sourceSha256':hashlib.sha256(video.read_bytes()).hexdigest(),'sourceFps':fps,'frames':len(frames),'duration':15,'cell':[480,264],'columns':8,'rows':6,'sheets':sheets,'poster':f'{kind}-poster.png'}
    (OUT/f'{kind}-swim.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    results.append(result)
  (OUT/'report.json').write_text(json.dumps(results,indent=2),encoding='utf-8')

if __name__=='__main__':main()
