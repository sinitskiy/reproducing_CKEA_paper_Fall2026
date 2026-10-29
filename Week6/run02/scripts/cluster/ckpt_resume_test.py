#!/usr/bin/env python3
"""AGENTS.md C.9 - deliberate-timeout checkpoint/resume proof.
Does real GPU work (matmuls), keeps a step counter and a running state tensor whose
SHA256 is printed each step, checkpoints on SIGUSR1 and on a self-imposed deadline,
and resumes from the checkpoint. A clean resume means the step counter continues AND
the state hash chain continues (i.e. the hash at step N on resume equals what an
uninterrupted run would have produced)."""
import os, sys, time, signal, hashlib, json, torch

CK = sys.argv[1]; TOTAL = int(sys.argv[2]); DEADLINE_S = float(sys.argv[3])
T0 = time.time()
dev = "cuda" if torch.cuda.is_available() else "cpu"
print(f"device={dev} name={torch.cuda.get_device_name(0) if dev=='cuda' else '-'}", flush=True)

stop = {"f": False}
signal.signal(signal.SIGUSR1, lambda *a: (print("SIGUSR1 -> checkpoint", flush=True),
                                          stop.__setitem__("f", True)))

step = 0
torch.manual_seed(7)
state = torch.zeros(256, 256, device=dev)
if os.path.exists(CK):
    c = torch.load(CK, map_location=dev)
    step = c["step"]; state = c["state"].to(dev)
    print(f"RESUMED from {CK} at step={step} hash={c['hash']}", flush=True)

def h(t): return hashlib.sha256(t.detach().float().cpu().numpy().tobytes()).hexdigest()[:16]

def save():
    torch.save({"step": step, "state": state.cpu(), "hash": h(state)}, CK + ".tmp")
    os.replace(CK + ".tmp", CK)
    print(f"CHECKPOINT step={step} hash={h(state)}", flush=True)

while step < TOTAL:
    g = torch.Generator(device=dev).manual_seed(1000 + step)
    a = torch.randn(1024, 1024, device=dev, generator=g)
    state = (state + (a @ a.T)[:256, :256]).div(1.0001)
    torch.cuda.synchronize() if dev == "cuda" else None
    step += 1
    print(f"PROGRESS step={step}/{TOTAL} hash={h(state)} t={time.time()-T0:.0f}s", flush=True)
    time.sleep(2)
    if stop["f"] or time.time() - T0 > DEADLINE_S:
        save(); print("EXIT_FOR_RESUME", flush=True); sys.exit(0)
save()
print("ALL_STEPS_COMPLETE", flush=True)
