# Casting sheet: paints candidates for each role. casting.py <model dir> <out dir> [name ...]
import gc, os, sys, time
import torch
from diffusers import Flux2KleinPipeline

STYLE = ("Realistic 2D digital painting, a hand-painted frame from a high-end animated drama film for adults, lifelike "
         "human proportions, believable everyday face with natural asymmetry and skin texture, visible painterly brush "
         "strokes, soft window light. 2D artwork, not a photograph, not 3D. Casting portrait, chest up, one person, "
         "softly blurred office break room behind. ")
CAST = {
    "A1": "A woman of 34, warm brown skin, dark curly hair in a loose bun, expressive eyebrows, rust-coloured blouse, dry amused smirk.",
    "A2": "A woman of 45, fair freckled skin, short auburn bob, laugh lines, dark green sweater, tired but funny look, one eyebrow raised.",
    "A3": "A man of 38, medium olive skin, short dark beard, slightly receding dark hair, rolled-up white shirt sleeves, loosened navy tie, comic look of disbelief.",
    "A4": "A stocky man of 50, dark brown skin, short greying hair, grey moustache, burgundy cardigan over a shirt, kind eyes, grumpy pout.",
    "S1": "A thin man of 23, light tan skin, messy black hair, round glasses, pale blue shirt too large for him, shy, anxious, gentle eyes.",
    "S2": "A tall lanky man of 25, dark brown skin, short natural hair, plain grey button-up shirt with a worn collar, soft worried smile.",
    "S3": "A man of 24, pale skin, sandy brown hair falling over his forehead, faint stubble, faded green polo shirt, tired eyes, sincere.",
    "S4": "A man of 26, East Asian, neat short black hair, simple cream shirt with a visitor lanyard, quiet, polite, a little sad.",
}


def main():
    model, out = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or list(CAST)
    os.makedirs(out, exist_ok=True)
    pipe = Flux2KleinPipeline.from_pretrained(model, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    with torch.no_grad():
        texts = {k: pipe.encode_prompt(prompt=STYLE + CAST[k])[0] for k in names}
    del pipe
    gc.collect()
    print("prompts read", flush=True)
    pipe = Flux2KleinPipeline.from_pretrained(model, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16)
    for k in names:
        t = time.time()
        img = pipe(prompt_embeds=texts[k], width=640, height=800, num_inference_steps=4, guidance_scale=1.0,
                   generator=torch.Generator().manual_seed(21)).images[0]
        img.save(f"{out}/{k}.png")
        print(k, img.size, round(time.time() - t), "s", flush=True)


main()
