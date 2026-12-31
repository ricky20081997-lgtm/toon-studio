import sys,numpy as np,soundfile as sf,librosa,subprocess
O="/home/user/vs/out/";gap=[.45,.55,.6,.45,.5,.5,.55,.7,.5,.4,.6,.6,.7,.55,0]
for k in(sys.argv[1:] or ("female","male")):
    out=[];f0=[];tot=0
    for i in range(15):
        w,r=sf.read(f"{O}{k}-L{i:02d}.wav"); raw=len(w)/r
        w,_=librosa.effects.trim(w,top_db=40)
        y=librosa.resample(w,orig_sr=r,target_sr=16000); p,v,_=librosa.pyin(y,fmin=60,fmax=400,sr=16000); f0.append((round(float(np.nanmedian(p))) if v.any() else None, round(float(v.mean()),2)))
        w=w*(0.08/np.sqrt((w**2).mean())); n=int(.01*r); w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n)
        out+=[w,np.zeros(int(gap[i]*r))]
    a=np.concatenate(out); sf.write(f"{O}{k}-full.wav",a/max(1,abs(a).max()/.95),r); print(k,round(len(a)/r,1),"s pitch",f0)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f"{O}{k}-full.wav","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-ar","48000","-b:a","192k",f"/home/user/toon-studio/videos/wrong-lunch/out/voicestudio-{k}.mp3"],check=True)
