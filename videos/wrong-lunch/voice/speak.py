import sys,time,importlib.util,os,json
os.environ["CUDA_VISIBLE_DEVICES"]=""
import torch,soundfile as sf
torch.set_num_threads(4)
sp=importlib.util.spec_from_file_location("vs","/home/user/voicestudio-src/backend/engines/voxcpm2_subprocess/main.py")
vs=importlib.util.module_from_spec(sp); sp.loader.exec_module(vs)
from voxcpm import VoxCPM
P="/home/user/vs/model"
with vs._checkpoint_precision(P,"cpu"): m=VoxCPM.from_pretrained(P,load_denoiser=False,optimize=False,device="cpu")
R=m.tts_model.sample_rate
L=json.load(open("/home/user/toon-studio/videos/wrong-lunch/script.json"))["lines"]
S=["annoyed but amused","deadpan, amused","amused disbelief","mischievous, plotting","quiet, sneaky, suspenseful","surprised, hushed","puzzled, softening","soft, tender, touched","quiet, sad, sincere","urgent, panicked, funny","warm, laughing, relieved","warm, gentle, happy","calm, nostalgic","soft wonder, building","tender, heartfelt, slow"]
D="American {} in their thirties, warm friendly storyteller, natural conversational tone, amused, like telling a friend a funny story"
O="/home/user/vs/out"; os.makedirs(O,exist_ok=True)
for k in ("female","male"):
    ref=f"{O}/{k}0.wav"
    if not os.path.exists(ref):
        torch.manual_seed(7); w=m.generate(**vs.generation_kwargs(L[0]+" "+L[1],description=D.format("woman"))); sf.write(ref,w,R)
    for i,x in enumerate(L):
        t=time.time(); torch.manual_seed(7+i)
        w=m.generate(**vs.generation_kwargs(x,ref_audio=ref,instruct=S[i]+", natural storytelling")); sf.write(f"{O}/{k}-L{i:02d}.wav",w,R)
        print(k,i,round(len(w)/R,1),"s in",round(time.time()-t),flush=True)
print("DONE",flush=True)
