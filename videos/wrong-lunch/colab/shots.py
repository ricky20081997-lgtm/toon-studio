# The moving shots, and what should happen in each. encode: shots.py text <model dir> <out dir>; work file: shots.py work <out file> name ...
import json, sys
LOOK = "Realistic 2D painted animation, hand-painted drama film frame, painterly brush texture, consistent character, stable background, smooth natural motion. "
LEAD, SAM = "the woman with a curly bun and a rust-coloured blouse", "the young man with short hair in a grey shirt"
SHOTS = {
    "01-empty": f"{LEAD} stares into the empty fridge, blinks in disbelief, frowns, shakes her head slightly and sighs. Slow push in.",
    "02-bag": f"{LEAD} writes on a brown paper lunch bag with a black marker, then looks up with a satisfied nod. Slow push in.",
    "04-sauce": f"{LEAD} grins mischievously while red hot sauce pours steadily from the bottle onto the bread. Slow push in, warm lamp light flickers softly.",
    "05-hide": f"{LEAD} crouches behind the copy machine, peeks out, her wide eyes dart from side to side, she leans forward a little. Slow push in.",
    "06-sam": f"{SAM} stands at the open fridge holding a paper bag, glances nervously around, then lowers his eyes to the bag. Slow push in.",
    "07-cut": f"Hands of {SAM} carefully wrap half of a sandwich in white paper, folding the paper over gently. Static camera.",
    "07-cutb": f"Hands of {SAM} carefully wrap half of a sandwich in white paper, folding the paper over gently. Static camera.",
    "08-phone": f"{SAM} speaks softly into his phone, a tender smile grows, his eyes are damp, he nods gently and blinks. Very slow push in.",
    "09-worry": f"{SAM} looks down at the small wrapped sandwich, breathes out slowly, swallows, eyes tired and sad. Very slow push in.",
    "10-yell": f"{LEAD} bursts into the break room and shouts in panic, one arm stretched out, hair bouncing. Quick handheld camera.",
    "11-laugh": f"{LEAD} and {SAM} laugh hard together at the table, shoulders shaking, heads tilting back. Gentle camera drift.",
    "12-two": f"{LEAD} smiles warmly and places a second brown paper lunch bag next to the first one on the counter. Slow push in.",
    "13-years": "Sunlight moves slowly across an empty office break room, leaves outside the window sway, dust floats in the golden light. Slow push in.",
    "14-open": f"{LEAD}, a few years older, opens the fridge and pauses, surprised, light spreading over her face, her eyebrows lift. Slow push in.",
    "15-myturn": f"{LEAD}, a few years older, presses her hand to her heart, smiles through happy tears, breathes in and laughs softly. Slow push in, golden light.",
}
PICTURE = {"15-myturn": "14-myturn"}

if sys.argv[1] == "text":
    import os, torch
    from transformers import AutoTokenizer, UMT5EncoderModel
    os.makedirs(sys.argv[3], exist_ok=True)
    tok = AutoTokenizer.from_pretrained(sys.argv[2], subfolder="tokenizer")
    enc = UMT5EncoderModel.from_pretrained(sys.argv[2], subfolder="text_encoder", dtype=torch.bfloat16)
    with torch.no_grad():
        for k, p in SHOTS.items():
            t = tok([LOOK + p], padding="max_length", max_length=512, truncation=True, return_attention_mask=True, return_tensors="pt")
            n = int(t.attention_mask.sum()); e = enc(t.input_ids, t.attention_mask).last_hidden_state
            torch.save(e[:, :n].half().clone(), f"{sys.argv[3]}/{k}.pt"); print(k, n, bool(torch.isfinite(e).all()), float(e.float().abs().max()), flush=True)
else:
    names = sys.argv[3:] or list(SHOTS)
    json.dump([dict(name=k, image=PICTURE.get(k, k) + ".jpg", width=576, height=1024, frames=97, seed=7) for k in names], open(sys.argv[2], "w"), indent=1)
