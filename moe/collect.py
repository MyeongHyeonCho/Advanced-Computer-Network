"""Collect actual greedy decode choices. No router changes, teacher forcing or prefill in the trace."""

import argparse
import hashlib
import json
import platform
import resource
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
import transformers
from transformers import AutoModelForCausalLM

REVISION = "6d84c48581ece794365f2b8e9cfb043c68ade9c5"
MODEL = "allenai/OLMoE-1B-7B-0924"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sync(device):
    if device == "cuda":
        torch.cuda.synchronize()


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


@torch.inference_mode()
def run(args):
    torch.set_num_threads(args.threads)
    torch.manual_seed(20261214)
    dst = Path(args.out)
    dst.mkdir(exist_ok=True, parents=True)
    prompts = Path("data/prompts.jsonl")
    rows = list(map(json.loads, prompts.read_text().splitlines()))
    assert [p["id"] for p in rows] == list(range(512))
    assert len(set(tuple(p["tokens"]) for p in rows)) == 512
    inputs = torch.tensor([p["tokens"] for p in rows][: args.count], dtype=torch.long)
    assert inputs.shape == (args.count, 24)
    dev = args.device
    if dev == "cuda":
        torch.cuda.reset_peak_memory_stats()
    t0 = perf_counter()
    model = (
        AutoModelForCausalLM.from_pretrained(
            args.model,
            local_files_only=True,
            torch_dtype=torch.bfloat16,
            attn_implementation="sdpa",
        )
        .eval()
        .to(dev)
    )
    # Avoid materializing a batch of transposed 50,304 x 2,048 matrices on CPU
    # when the last position of the prefill tensor has a non-contiguous stride.
    model.lm_head.register_forward_pre_hook(lambda m, arg: (arg[0].contiguous(),))
    config = model.config
    assert (
        config.hidden_size,
        config.num_experts,
        config.num_hidden_layers,
        config.num_experts_per_tok,
        config.norm_topk_prob,
    ) == (2048, 64, 16, 8, False)
    pcount = sum(p.numel() for p in model.parameters())
    assert pcount == 6919161856
    sync(dev)
    info = dict(
        model=MODEL,
        revision=REVISION,
        n_params=pcount,
        dtype="bfloat16",
        device=dev,
        python=platform.python_version(),
        torch=torch.__version__,
        transformers=transformers.__version__,
        numpy=np.__version__,
        backend=torch.cuda.get_device_name()
        if dev == "cuda"
        else next(
            s.split(":")[-1].strip()
            for s in Path("/proc/cpuinfo").read_text().splitlines()
            if s.startswith("model name")
        ),
        threads=args.threads,
        steps=args.steps,
        batch=args.batch,
        n_requests=len(inputs),
        prompt_sha256=sha(prompts),
        prefill_tokens=24,
        load_s=perf_counter() - t0,
        decode="greedy fixed length; EOS retained",
        attention="sdpa",
        kv_cache=True,
        batches=[],
    )
    print(json.dumps(info), flush=True)
    # Measure a representative expert on the same device. Buffers are local, hot and synthetic.
    expert = model.model.layers[8].mlp.experts[0]
    info["expert_L8_E0_us"] = {}
    for size in (2, 8, 64):
        x = torch.randn(size, 2048, dtype=torch.bfloat16, device=dev)
        samples = []
        for _ in range(35):
            sync(dev)
            start = perf_counter()
            expert(x)
            sync(dev)
            samples.append(1e6 * (perf_counter() - start))
        info["expert_L8_E0_us"][str(size)] = samples[5:]
    all_ids, all_tokens = [], []
    for batch_i, x in enumerate(inputs.split(args.batch)):
        print("prefill", batch_i, len(x), flush=True)
        sync(dev)
        t = perf_counter()
        out = model(x.to(dev), use_cache=True, logits_to_keep=1)
        sync(dev)
        t1 = perf_counter()
        timings = dict(prefill_s=t1 - t, decode_s=[])
        print("prefill s", t1 - t, "RSS(MiB)", rss(), flush=True)
        route, tokens = [], []
        # Avoid invoking the optional training-only auxiliary loss on CPU.
        # Hooks observe each gate once per decode pass and never mutate its output.
        logits = []
        hooks = [
            layer.mlp.gate.register_forward_hook(lambda m, args, value: logits.append(value))
            for layer in model.model.layers
        ]
        for step in range(args.steps):
            logits.clear()
            start = perf_counter()
            y = out.logits[:, -1].argmax(-1, keepdim=True)
            tokens.append(y[:, 0])
            # Request only final-position logits, with actual generated IDs as next input.
            out = model(
                y,
                past_key_values=out.past_key_values,
                use_cache=True,
                output_router_logits=False,
                logits_to_keep=1,
            )
            assert len(logits) == 16
            # Match Transformers OlmoeSparseMoeBlock.forward, including BF16 ties.
            ids = torch.stack(
                [
                    torch.topk(logit.softmax(dim=1, dtype=torch.float32), 8, dim=-1).indices
                    for logit in logits
                ],
                1,
            )
            assert ids.shape == (len(x), 16, 8)
            route.append(ids.byte())
            sync(dev)
            timings["decode_s"].append(perf_counter() - start)
            print(
                "decode",
                batch_i,
                step + 1,
                round(timings["decode_s"][-1], 4),
                "s",
                "RSS(MiB)",
                round(rss()),
                flush=True,
            )
        for hook in hooks:
            hook.remove()
        info["batches"].append(timings)
        all_ids.append(torch.stack(route, 1).cpu().numpy())
        all_tokens.append(torch.stack(tokens, 1).cpu().numpy().astype(np.int32))
        del out, route, tokens
    ids, tokens = np.concatenate(all_ids), np.concatenate(all_tokens)
    assert ids.max() < 64 and (np.diff(np.sort(ids, axis=-1), axis=-1) > 0).all()
    np.savez_compressed(dst / "trace.npz", experts=ids, tokens=tokens)
    info.update(
        trace_sha256=sha(dst / "trace.npz"),
        assignments=ids.size,
        requests_with_eos=int((tokens == config.eos_token_id).any(1).sum()),
        peak_rss_MiB=rss(),
        elapsed_s=perf_counter() - t0,
    )
    if dev == "cuda":
        info.update(
            peak_allocated_MiB=torch.cuda.max_memory_allocated() / 2**20,
            peak_reserved_MiB=torch.cuda.max_memory_reserved() / 2**20,
        )
    (dst / "collector.json").write_text(json.dumps(info, indent=2) + "\n")
    print("completed", info["trace_sha256"], info["elapsed_s"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--device", choices=["cuda", "cpu"], default="cpu")
    p.add_argument("--model", default=".work/model")
    p.add_argument("--threads", type=int, default=12)
    p.add_argument("--batch", type=int, default=512)
    p.add_argument("--count", type=int, default=512)
    p.add_argument("--steps", type=int, default=64)
    p.add_argument("--out", default="data")
    run(p.parse_args())
