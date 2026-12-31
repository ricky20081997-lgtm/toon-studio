# Re-records breathy lines: tries a few seeds, keeps the take with the most voiced sound. retake.py <voice> <line>...
import sys,importlib.util,os,json
os.environ["CUDA_VISIBLE_DEVICES"]=""
import torch,soundfile as sf,numpy as np,librosa
torch.set_num_threads(4)
sp=importlib.util.spec_from_file_location("vs","/home/user/voicestudio-src/backend/engines/voxcpm2_subprocess/main.py")
vs=importlib.util.module_from_spec(sp); sp.loader.exec_module(vs)
from voxcpm import VoxCPM
P="/home/user/vs/model"
with vs._checkpoint_precision(P,"cpu"): m=VoxCPM.from_pretrained(P,load_denoiser=False,optimize=False,device="cpu")
R=m.tts_model.sample_rate; O="/home/user/vs/out/"; k=sys.argv[1]
L=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../script.json")))["lines"]
S={1:"amused, clear full voice",2:"amused disbelief, clear full voice",3:"playful, clear full voice",10:"warm, cheerful, clear full voice",12:"warm, nostalgic, clear full voice"}
for i in map(int,sys.argv[2:]):
    best=None
    for seed in (101,202,303):
        torch.manual_seed(seed); w=np.asarray(m.generate(**vs.generation_kwargs(L[i],ref_audio=f"{O}{k}0.wav",instruct=S.get(i,"warm, clear full voice")))).squeeze()
        y,_=librosa.effects.trim(librosa.resample(w,orig_sr=R,target_sr=16000),top_db=40)
        p,v,_=librosa.pyin(y,fmin=60,fmax=400,sr=16000); s=float(v.mean())
        print(k,i,seed,round(len(w)/R,1),"s voiced",round(s,2),"pitch",round(float(np.nanmedian(p))) if v.any() else None,flush=True)
        if best is None or s>best[0]: best=(s,w)
    sf.write(f"{O}{k}-L{i:02d}.wav",best[1],R)
