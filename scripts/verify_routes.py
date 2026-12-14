"""Observe OLMoE's own top-k returns, independently of the collection hooks.

Run from the repository root with weights in .work/model. Two generated tokens
are fed back to the model and their 16 actual top-8 decisions are compared.
"""

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
import transformers

ROOT = Path(__file__).resolve().parents[1]
STEPS = 2


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(folder, prompts_sha):
    meta = json.loads((folder / "collector.json").read_text())
    path = folder / "trace.npz"
    if sha256(path) != meta["trace_sha256"] or prompts_sha != meta["prompt_sha256"]:
        raise ValueError(f"Unexpected trace or prompt digest in {folder}")
    with np.load(path, allow_pickle=False) as arrays:
        tokens = arrays["tokens"][:, :STEPS]
        experts = arrays["experts"][:, :STEPS]
    n = meta["n_requests"]
    if tokens.shape != (n, STEPS) or experts.shape != (n, STEPS, 16, 8):
        raise ValueError(f"Unexpected trace shape in {folder}")
    return meta, (tokens, experts)


@torch.inference_mode()
def capture(model, inputs):
    batch = len(inputs)
    output = model(inputs, use_cache=True, output_router_logits=False, logits_to_keep=1)
    generated, selections = [], []
    original_topk = torch.topk

    def observe(*args, **kwargs):
        actual = original_topk(*args, **kwargs)
        if actual.indices.shape != (batch, 8) or args[0].shape != (batch, 64):
            raise RuntimeError("Unexpected top-k call during OLMoE decode")
        calls.append(actual.indices.clone())
        return actual

    # The prefill pass is over. Only record the calls inside each decode step.
    with patch.object(torch, "topk", observe):
        for _ in range(STEPS):
            calls = []
            token = output.logits[:, -1].argmax(dim=-1)
            generated.append(token)
            output = model(
                token[:, None],
                use_cache=True,
                past_key_values=output.past_key_values,
                output_router_logits=False,
                logits_to_keep=1,
            )
            if len(calls) != 16:
                raise RuntimeError(f"Expected 16 router calls, saw {len(calls)}")
            selections.append(torch.stack(calls, dim=1))
    return torch.stack(generated, dim=1).numpy(), torch.stack(selections, dim=1).numpy()


def compare(observed, saved):
    ids, choices = observed
    tokens, experts = saved
    if ids.shape != tokens.shape or choices.shape != experts.shape:
        raise ValueError("Observed and reference shapes differ")
    keep = choices == experts
    ordered = keep.all(axis=-1)
    sets = (np.sort(choices, axis=-1) == np.sort(experts, axis=-1)).all(axis=-1)
    return {
        "token_count": ids.size,
        "token_matches": int((ids == tokens).sum()),
        "router_count": ordered.size,
        "ordered_top8_matches": int(ordered.sum()),
        "unordered_top8_matches": int(sets.sum()),
        "expert_id_count": keep.size,
        "expert_id_matches_at_same_position": int(keep.sum()),
        "exact": bool((ids == tokens).all() and keep.all()),
    }


def main():
    prompts = ROOT / "data/prompts.jsonl"
    prompt_sha = sha256(prompts)
    inputs = torch.tensor([json.loads(p)["tokens"] for p in prompts.read_text().splitlines()])
    pilot, pilot_ref = reference(ROOT / "data/pilot", prompt_sha)
    main_meta, main_ref = reference(ROOT / "data", prompt_sha)
    batch = main_meta["batch"]
    if pilot["batch"] != 8 or not 8 <= batch <= 512 or tuple(inputs.shape) != (512, 24):
        raise ValueError("Expected 8 (pilot), 8–512 (main) and 512 prompts of 24 tokens")

    torch.set_num_threads(12)
    torch.manual_seed(20261214)
    model = (
        transformers.AutoModelForCausalLM.from_pretrained(
            ROOT / ".work/model",
            local_files_only=True,
            torch_dtype=torch.bfloat16,
            attn_implementation="sdpa",
        )
        .eval()
        .cpu()
    )
    small = capture(model, inputs[:8])
    checks = {
        "method": "Observe returned torch.topk indices in model during greedy decode",
        "main_batch": batch,
        "steps_per_request": STEPS,
        "prompt_sha256": prompt_sha,
        "pilot_sha256": pilot["trace_sha256"],
        "main_sha256": main_meta["trace_sha256"],
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "threads": torch.get_num_threads(),
        "device": "cpu",
        "dtype": "bfloat16",
        "attention": "sdpa",
        "batch8_vs_pilot": compare(small, pilot_ref),
        "batch8_vs_main_first8": compare(small, tuple(a[:8] for a in main_ref)),
    }
    print(json.dumps(checks, indent=2), flush=True)
    # Shape differences can affect BF16 results. Compare at the original shape
    # independently before interpreting any discrepancy as a recording error.
    # Reproduce the main run's contiguous layout for the final projection.
    # Compare with the unmodified 8-request pass before increasing the batch.
    model.lm_head.register_forward_pre_hook(lambda m, args: (args[0].contiguous(),))
    with_layout = capture(model, inputs[:8])
    checks["batch8_contiguous_lm_head_vs_pilot"] = compare(with_layout, pilot_ref)
    checks["main_contiguous_lm_head"] = True
    matched = capture(model, inputs[:batch])
    checks["matched_main_batch_vs_main"] = compare(matched, tuple(a[:batch] for a in main_ref))
    print("Matched main shape", checks["matched_main_batch_vs_main"], flush=True)
    checks["matched_shape_pass"] = (
        checks["batch8_vs_pilot"]["exact"] and checks["matched_main_batch_vs_main"]["exact"]
    )
    out = ROOT / "results/route_check.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(checks, indent=2) + "\n")
    if not checks["matched_shape_pass"]:
        raise SystemExit("A matched-shape verification failed. Inspect results/route_check.json.")


if __name__ == "__main__":
    main()
