"""Runs fast_clips in the background, shows a live panel with the time left, then disconnects the Colab runtime."""
import json, os, queue, subprocess, sys, threading, time


def clock(s):
    s = max(0, int(s)); h, m = s // 3600, s % 3600 // 60
    return f"{h} h {m:02d} min" if h else f"{m} min {s % 60:02d} s"


def panel(p, at, start):
    now = time.time(); left = p["seconds"] - (now - at); done, total = p["done"], max(1, p["total"])
    if p["what"] == "Finished": big = "All done"
    elif left > 0: big = ("About " if p["measured"] else "Roughly ") + clock(left) + " left"
    else: big = "Almost there..."
    end = time.strftime("%H:%M", time.gmtime(now + max(0, left)))
    note = "" if p["measured"] or p["what"] == "Finished" else "This is a first guess. It gets accurate after the first clip."
    return (f'<div style="font-family:sans-serif;max-width:520px;padding:18px 20px;border-radius:14px;background:#23201c;color:#fff">'
            f'<div style="font-size:28px;font-weight:700">{big}</div>'
            f'<div style="margin:12px 0 8px;height:14px;border-radius:7px;background:#4a443c"><div style="height:14px;border-radius:7px;background:#f0b43c;width:{100 * done / total:.0f}%"></div></div>'
            f'<div style="font-size:16px">{done} of {total} clips done &nbsp;·&nbsp; {p["what"]}</div>'
            f'<div style="font-size:13px;color:#cfc6b8;margin-top:6px">Running for {clock(now - start)} &nbsp;·&nbsp; should end around {end} UTC. {note}</div></div>')


def run(folder):
    from IPython.display import HTML, display
    from google.colab import drive, runtime
    start = at = time.time(); last = dict(done=0, total=1, what="Starting", measured=False, seconds=2400)
    code = f"import sys; sys.path.insert(0, {folder!r}); import fast_clips; sys.exit(0 if fast_clips.serve({folder!r}) else 3)"
    env = dict(os.environ, PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    box = display(HTML(panel(last, at, start)), display_id=True)
    child = subprocess.Popen([sys.executable, "-u", "-W", "ignore", "-c", code], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = queue.Queue(); tail = []
    def read():
        for x in child.stdout: lines.put(x.rstrip())
    reader = threading.Thread(target=read, daemon=True); reader.start()
    try:
        while child.poll() is None or reader.is_alive() or not lines.empty():
            try:
                x = lines.get(timeout=2)
                if x.startswith("@@"): last = json.loads(x[2:]); at = time.time()
                else:
                    tail = (tail + [x])[-40:]
                    if x.startswith("[") and "min]" in x: print(x)
            except queue.Empty: pass
            box.update(HTML(panel(last, at, start)))
    except KeyboardInterrupt:
        child.kill(); print("Stopped by you. Finished clips are safe. Press play to go on from here."); return
    if child.returncode == 0: print("\nALL CLIPS DONE. Go to Claude and type: clips ready")
    else:
        with open(os.path.join(folder, "log.txt"), "a") as f: f.write(f"\nENDED WITH A PROBLEM, code {child.returncode}\n" + "\n".join(tail) + "\n")
        print("\nIt ended with a problem. Finished clips are safe. Go to Claude and type: colab error")
    print("Saving to your Drive, then disconnecting the runtime so it stops using your GPU time...")
    drive.flush_and_unmount(); time.sleep(3); runtime.unassign()
