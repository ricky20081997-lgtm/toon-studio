# Paints the realistic 2D scenes on the CPU with FLUX.2 klein 4B (Apache-2.0), using the chosen casting portraits
# (A1 lead, S2 Sam) as references. paint.py <model dir> <casting dir> <out dir> name[:seed] ...
import gc, os, sys, time
import torch
from PIL import Image
from diffusers import Flux2KleinPipeline

W, H = 720, 1280
STYLE = ("Realistic 2D digital painting, a hand-painted frame from a high-end animated drama film for adults, lifelike "
         "human proportions, visible painterly brush strokes, cinematic light. 2D artwork, not a photograph, not 3D. ")
LEAD = "the woman from the reference portrait (warm brown skin, dark curly hair in a loose bun, rust-coloured blouse)"
SAM = "the man from the reference portrait (dark brown skin, short natural hair, plain grey button-up shirt)"
ROOM = "a small office break room with sage green cabinets, a white fridge and a window"
SCENES = {
    "01-empty": (["A1"], f"Medium shot: {LEAD} stands at the open white fridge in {ROOM}, staring at an empty shelf, annoyed and in disbelief, cold fridge light on her face."),
    "03-note": ([], "Close-up inside an open white office fridge: the glass shelf is empty except for one large blank square yellow sticky note standing in the middle, facing the viewer. The note is empty, with no writing at all. Cold light, a comic feeling of emptiness."),
    "04-sauce": (["A1"], f"Medium shot in a home kitchen in the evening: {LEAD} grins mischievously while pouring bright red hot sauce from a plain unlabelled bottle onto an open sandwich on the counter, a brown paper bag beside it, warm lamp light."),
    "05-hide": (["A1"], f"{LEAD} crouches behind a large grey office copy machine and peeks around its edge with wide suspicious eyes, dim office corridor."),
    "06-sam": (["S2"], f"Seen from inside the break room: {SAM} stands at the open white fridge holding a brown paper lunch bag, glancing nervously over his shoulder, fridge light on his face, {ROOM}."),
    "08-phone": (["S2"], f"Intimate medium shot: {SAM} sits alone at a small table in {ROOM}. His right hand holds one phone to his ear, his other arm is folded on the table. Two small neat white paper packages lie on the table in front of him. Tender tired smile, glistening eyes, soft window light."),
    "02-bag": (["A1"], f"{LEAD} sits at her kitchen table in the morning, writing on a plain brown paper lunch bag with a black marker, determined little smile, soft morning light."),
    "07-cut": ([], "Over-the-table close-up, one man seen from the front, face out of frame: dark brown skin, plain grey button-up shirt. His two hands, one left and one right, gently press closed the folds of a small white paper package on a bare wooden table. A second identical closed white paper package lies beside it. Soft window light."),
    "09-worry": (["S2"], f"Close-up portrait: {SAM} looks down, tired sad eyes, lips pressed together, a small sandwich wrapped in white paper held in both hands, dim soft window light, {ROOM} blurred behind."),
    "10-yell": (["A1"], f"{LEAD} bursts through the doorway of {ROOM}, shouting in panic with her mouth wide open, one arm stretched out towards the viewer, dynamic comic pose."),
    "12-two": (["A1"], f"{LEAD} stands at the counter in {ROOM}, smiling warmly, setting down two brown paper lunch bags side by side, soft morning light."),
    "13-years": ([], f"Nobody in the picture: {ROOM}, an empty wooden table with two chairs, long golden evening sunlight across the floor, autumn leaves outside the window, nostalgic mood."),
    "14-open": (["A1"], f"{LEAD}, a few years older with some grey strands, opens the white fridge in {ROOM} and looks inside in surprise, eyebrows raised, warm light from the fridge on her face. One brown paper lunch bag stands alone on the shelf."),
    "16-note": ([], "Close-up inside an open white office fridge: one brown paper lunch bag stands on the glass shelf with one blank square yellow sticky note on its front. The note is empty, with no writing at all. Warm golden light."),
    "11-laugh": (["A1", "S2"], f"Two people sit side by side at a small table in {ROOM}, both laughing very hard with eyes squeezed shut: on the left {LEAD}, on the right {SAM}. A sandwich and a plain bottle of red sauce on the table, warm afternoon light."),
    "14-myturn": (["A1"], f"{LEAD}, a few years older with some grey strands, stands before the open fridge in {ROOM}, holding a brown paper lunch bag, one hand over her heart, eyes shining with happy tears, golden light."),
}


def main():
    model, cast, out = sys.argv[1:4]
    jobs = [(a.split(":") + ["11"])[:2] for a in sys.argv[4:]] or [(k, "11") for k in SCENES]
    os.makedirs(out, exist_ok=True)
    # 16 GB of memory: read the prompts first, drop the text model, then load the painter.
    pipe = Flux2KleinPipeline.from_pretrained(model, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    with torch.no_grad():
        texts = {k: pipe.encode_prompt(prompt=STYLE + SCENES[k][1])[0] for k, _ in jobs}
    del pipe
    gc.collect()
    pipe = Flux2KleinPipeline.from_pretrained(model, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
    for name, seed in jobs:
        t = time.time()
        refs = [Image.open(f"{cast}/{r}.png").convert("RGB").resize((512, 640)) for r in SCENES[name][0]]
        img = pipe(prompt_embeds=texts[name], image=refs or None, width=W, height=H, num_inference_steps=4,
                   guidance_scale=1.0, generator=torch.Generator().manual_seed(int(seed))).images[0]
        img.save(f"{out}/{name}.png")
        print(name, img.size, round(time.time() - t), "s", flush=True)


main()
