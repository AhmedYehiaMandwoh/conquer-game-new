"""picture -> mesh, one model on the graphics card at a time. make.py PICTURE OUT SEED DEPTH"""
import gc
import os
import sys
import time
import torch
from PIL import Image
from transformers import BitImageProcessor, Dinov2Model
from triposg.models.autoencoders import TripoSGVAEModel
from triposg.models.transformers import TripoSGDiTModel
from triposg.pipelines.pipeline_triposg import retrieve_timesteps
from triposg.schedulers import RectifiedFlowScheduler
from triposg.inference_utils import hierarchical_extract_geometry
import trimesh

W = "/w/TripoSG"
H = torch.float16
t0 = time.time()
say = lambda *a: print(f"[{time.time() - t0:.0f}s]", *a, f"| {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
jobs = [j.split(",") for j in sys.argv[1:]]              # picture,out,seed,depth


with torch.no_grad():
    todo = [j for j in jobs if not os.path.exists(j[1] + ".pt")]
    fx = BitImageProcessor.from_pretrained(W + "/feature_extractor_dinov2")
    enc = Dinov2Model.from_pretrained(W + "/image_encoder_dinov2", torch_dtype=H).cuda()
    conds = [enc(fx(Image.open(j[0]).convert("RGB"), return_tensors="pt").pixel_values.cuda().to(H)).last_hidden_state for j in todo]
    del enc
    gc.collect(); torch.cuda.empty_cache()
    say("pictures read")
    net = TripoSGDiTModel.from_pretrained(W + "/transformer", torch_dtype=H, low_cpu_mem_usage=True).cuda()
    say("model in")
    for j, c in zip(todo, conds):
        sch = RectifiedFlowScheduler.from_pretrained(W + "/scheduler")
        ts, _ = retrieve_timesteps(sch, 50, "cuda")
        g = torch.Generator("cuda").manual_seed(int(j[2]))
        x = torch.randn((1, 2048, net.config.in_channels), generator=g, device="cuda", dtype=H)
        c2 = torch.cat([torch.zeros_like(c), c])
        for t in ts:
            n = net(torch.cat([x, x]), t.expand(2), encoder_hidden_states=c2, return_dict=False)[0]
            u, k = n.chunk(2)
            x = sch.step(u + 7.0 * (k - u), t, x, return_dict=False)[0].to(H)
        torch.save(x.cpu(), j[1] + ".pt")
        say("shaped", j[1])
    del net
    gc.collect(); torch.cuda.empty_cache()
    vae = TripoSGVAEModel.from_pretrained(W + "/vae", torch_dtype=H).cuda()
    for j in jobs:
        x = torch.load(j[1] + ".pt").cuda()

        def ask(p, x=x):
            with torch.autocast("cuda", dtype=H):
                return vae.decode(x, sampled_points=p.to(H)).sample
        v, f = hierarchical_extract_geometry(ask, "cuda", bounds=1.005, dense_octree_depth=8, hierarchical_octree_depth=int(j[3]))[0]
        m = trimesh.Trimesh(v, f[:, ::-1], process=True)
        m.export(j[1] + ".ply")
        say("DONE", j[1], len(m.faces), m.bounds.round(3).tolist())
