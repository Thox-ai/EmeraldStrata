#!/usr/bin/env python3
"""Write small random GGUF models for architectures without a small public file.

Copyright (c) 2026 THOX.ai LLC. Distributed under the RustingStrata License 1.0.

The weights are random, so the output is noise; the point is that two engines
must compute the same noise. Needs `gguf` and `numpy`.

    python3 tools/synthetic.py OUTDIR
"""
import enum
import pathlib
import sys

import gguf
import numpy as np

EMBD, VOCAB, HEADS, KV, HD, FF = 64, 96, 4, 2, 32, 128
Q = gguf.GGMLQuantizationType


def build(path, arch, layers, *, experts=0, used=0, dense=0, shexp=0, sh_gate=False, delta=False, quant=Q.Q8_0,
          swa=None, sinks=False, rope=None, sections=None, gate_fn=0, scale=0.0, attn_gate=False, own_head=True, seed=0):
    rng = np.random.default_rng(seed)
    w = gguf.GGUFWriter(str(path), arch)
    u32, f32 = (lambda k, v: w.add_uint32(f"{arch}.{k}", v)), (lambda k, v: w.add_float32(f"{arch}.{k}", v))
    u32("block_count", layers)
    u32("embedding_length", EMBD)
    u32("attention.head_count", HEADS)
    u32("attention.head_count_kv", KV)
    u32("attention.key_length", HD)
    u32("feed_forward_length", FF)
    f32("attention.layer_norm_rms_epsilon", 1e-6)
    f32("rope.freq_base", 1e6)
    if experts:
        u32("expert_count", experts)
        u32("expert_used_count", used)
        u32("expert_feed_forward_length", FF)
        u32("leading_dense_block_count", dense)
        if gate_fn:
            u32("expert_gating_func", gate_fn)
        if scale:
            f32("expert_weights_scale", scale)
        if shexp:
            u32("expert_shared_feed_forward_length", shexp)
            u32("expert_shared_count", 1)
    if arch == "minicpm5_moe":
        w.add_bool(f"{arch}.expert_weights_norm", True)
    if swa:
        u32("attention.sliding_window", swa[0])
        w.add_array(f"{arch}.attention.sliding_window_pattern", swa[1])
    if rope:
        w.add_array(f"{arch}.attention.rope_pattern", rope)
    if sections:
        w.add_array(f"{arch}.rope.dimension_sections", sections)
    dk, nk, nv, inner, conv = 16, 2, 4, 64, 4
    if delta:
        for k, v in (("ssm.inner_size", inner), ("ssm.state_size", dk), ("ssm.group_count", nk), ("ssm.time_step_rank", nv), ("ssm.conv_kernel", conv)):
            u32(k, v)
        u32("full_attention_interval", 2)
    # Enough tokenizer metadata for a file both engines accept.
    w.add_tokenizer_model("gpt2")
    w.add_tokenizer_pre("qwen2")
    w.add_token_list([f"t{i}" for i in range(VOCAB)])
    w.add_token_types([1] * VOCAB)
    w.add_token_merges(["t 0"])

    def add(name, *shape, qt=None, std=0.12, mean=0.0):
        a = rng.normal(mean, std, shape).astype(np.float32)
        qt = Q.F32 if qt is None else qt
        if qt == Q.F32:
            w.add_tensor(name, a)
        else:
            w.add_tensor(name, gguf.quants.quantize(a, qt), raw_dtype=qt)

    def norm(name, n):
        add(name, n, std=0.1, mean=1.0)

    add("token_embd.weight", VOCAB, EMBD, qt=quant)
    if own_head:
        add("output.weight", VOCAB, EMBD, qt=quant)
    norm("output_norm.weight", EMBD)
    qs = 2 * HD if delta or arch.startswith("qwen35") or arch == "qwen3next" else HD
    post = "post_attention_norm" if arch.startswith("qwen35") or arch == "qwen3next" else "ffn_norm"
    for il in range(layers):
        p = f"blk.{il}."
        norm(p + "attn_norm.weight", EMBD)
        norm(p + post + ".weight", EMBD)
        if delta and (il + 1) % 2:
            ch = inner + 2 * nk * dk
            add(p + "attn_qkv.weight", ch, EMBD, qt=quant)
            add(p + "attn_gate.weight", inner, EMBD, qt=quant)
            add(p + "ssm_beta.weight", nv, EMBD)
            add(p + "ssm_alpha.weight", nv, EMBD)
            add(p + "ssm_out.weight", EMBD, inner, qt=quant)
            add(p + "ssm_dt.bias", nv, std=1.0)
            add(p + "ssm_a", nv, std=0.2, mean=-1.0)
            add(p + "ssm_conv1d.weight", ch, conv, std=0.4)
            norm(p + "ssm_norm.weight", inner // nv)
        else:
            add(p + "attn_q.weight", HEADS * qs, EMBD, qt=quant)
            add(p + "attn_k.weight", KV * HD, EMBD, qt=quant)
            add(p + "attn_v.weight", KV * HD, EMBD, qt=quant)
            add(p + "attn_output.weight", EMBD, HEADS * HD, qt=quant)
            if attn_gate:
                add(p + "attn_gate.weight", HEADS * HD, EMBD, qt=quant)
            else:
                norm(p + "attn_q_norm.weight", HD)
                norm(p + "attn_k_norm.weight", HD)
            if sinks:
                add(p + "attn_sinks.weight", HEADS, std=1.0)
        if experts and il >= dense:
            add(p + "ffn_gate_inp.weight", experts, EMBD)
            add(p + "ffn_gate_exps.weight", experts, FF, EMBD, qt=quant)
            add(p + "ffn_up_exps.weight", experts, FF, EMBD, qt=quant)
            add(p + "ffn_down_exps.weight", experts, EMBD, FF, qt=quant)
            if arch == "minicpm5_moe":
                add(p + "exp_probs_b.bias", experts, std=0.3)
            if shexp:
                add(p + "ffn_gate_shexp.weight", shexp, EMBD, qt=quant)
                add(p + "ffn_up_shexp.weight", shexp, EMBD, qt=quant)
                add(p + "ffn_down_shexp.weight", EMBD, shexp, qt=quant)
                if sh_gate:
                    add(p + "ffn_gate_inp_shexp.weight", 1, EMBD)
        else:
            add(p + "ffn_gate.weight", FF, EMBD, qt=quant)
            add(p + "ffn_up.weight", FF, EMBD, qt=quant)
            add(p + "ffn_down.weight", EMBD, FF, qt=quant)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()


class Extra(enum.IntEnum):  # Not in the gguf package.
    Q2_0 = 42


# For each packed type: where its half-float fields are in a block, and the
# largest value to put there, so that random codes give weights of about 0.1.
PACKED = [
    (Q.Q8_0, [0], 2e-3), (Q.Q2_K, [80, 82], 5e-3), (Q.Q3_K, [108], 1e-3), (Q.Q4_K, [0, 2], 3e-4), (Q.Q5_K, [0, 2], 2e-4), (Q.Q6_K, [208], 1e-4),
    (Q.Q4_0, [0], 2e-2), (Q.Q4_1, [0, 2], 2e-2), (Q.Q5_0, [0], 1e-2), (Q.Q5_1, [0, 2], 1e-2), (Extra.Q2_0, [0], 1e-1), (Q.IQ4_NL, [0], 2e-3),
    (Q.IQ4_XS, [0], 1e-4), (Q.IQ1_S, [0], 2e-2), (Q.IQ1_M, None, 2e-2), (Q.IQ2_XXS, [0], 1e-3), (Q.IQ2_XS, [0], 1e-3), (Q.IQ2_S, [0], 1e-3),
    (Q.IQ3_XXS, [0], 1e-3), (Q.IQ3_S, [0], 1e-3),
]


def write_qwen4(path, *, hc=4, top_k=8, quant=Q.Q8_0, merged=True, parts=1, seed=100):
    """A small qwen4exp model: residual streams, n-gram embeddings, sparse attention, DeltaNet, experts."""
    arch, layers, e, vocab = "qwen4exp", 4, 256, VOCAB
    heads, kv, hd, ff, experts, rank = 8, 1, 32, 256, 8, 32
    dk, nk, nv, inner, idx_h, idx_d = 32, 2, 4, 128, 4, 32
    ch, d = inner + 2 * nk * dk, hc * e
    rng = np.random.default_rng(seed)
    w = gguf.GGUFWriter(str(path), arch, split_max_tensors=0 if parts == 1 else 40)
    for k, v in (("block_count", layers), ("embedding_length", e), ("attention.head_count", heads), ("attention.head_count_kv", kv),
                 ("attention.key_length", hd), ("feed_forward_length", ff), ("expert_count", experts), ("expert_used_count", 3),
                 ("expert_feed_forward_length", ff), ("expert_shared_feed_forward_length", ff), ("full_attention_interval", 2),
                 ("ssm.inner_size", inner), ("ssm.state_size", dk), ("ssm.group_count", nk), ("ssm.time_step_rank", nv), ("ssm.conv_kernel", 4),
                 ("hyper_connection.count", hc), ("hyper_connection.low_rank", rank), ("embedding_length_per_layer_input", 32),
                 ("ple.heads_per_ngram", 4), ("ple.ngram_size", 3), ("ple.conv_kernel", 4), ("ple.eos_token_id", 5),
                 ("attention.indexer.head_count", idx_h), ("attention.indexer.key_length", idx_d), ("attention.indexer.top_k", top_k),
                 ("rope.dimension_count", 16)):
        w.add_uint32(f"{arch}.{k}", v)
    w.add_float32(f"{arch}.attention.layer_norm_rms_epsilon", 1e-6)
    w.add_float32(f"{arch}.rope.freq_base", 1e7)
    w.add_array(f"{arch}.rope.dimension_sections", [3, 3, 2, 0])
    sizes = [31, 37, 41, 43, 47, 53, 59, 61]
    # Large enough that the hash wraps at 64 bits.
    w.add_key_value(f"{arch}.ple.layer_multipliers", [0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9],
                    gguf.GGUFValueType.ARRAY, sub_type=gguf.GGUFValueType.UINT64)
    w.add_array(f"{arch}.ple.head_vocab_sizes", sizes)
    w.add_array(f"{arch}.ple.head_offsets", [sum(sizes[:i]) for i in range(8)])
    w.add_tokenizer_model("gpt2")
    w.add_tokenizer_pre("qwen2")
    w.add_token_list([f"t{i}" for i in range(vocab)])
    w.add_token_types([1] * vocab)
    w.add_token_merges(["t 0"])

    def add(name, *shape, qt=None, std=0.06, mean=0.0):
        a = rng.normal(mean, std, shape).astype(np.float32)
        if qt is None:
            w.add_tensor(name, a)
        else:
            w.add_tensor(name, gguf.quants.quantize(a, qt), raw_dtype=qt)

    def norm(name, n):
        add(name, n, std=0.1, mean=1.0)

    def hyper(p, inject=True):
        norm(p + "norm.weight", d)
        if inject and merged:
            add(p + "down_inject.weight", rank + hc, d, qt=quant)
        else:
            add(p + "down.weight", rank, d, qt=quant)
            if inject:
                add(p + "inject.weight", hc, d, qt=quant)
        add(p + "up.weight", d, rank, qt=quant)

    add("token_embd.weight", vocab, e, qt=quant)
    add("output.weight", vocab, e, qt=quant)
    add("per_layer_token_embd.weight", sum(sizes), 32, qt=quant, std=0.5)
    hyper("output_hc_", inject=False)
    for il in range(layers):
        p = f"blk.{il}."
        hyper(p + "hc_attn_")
        hyper(p + "hc_ffn_")
        if il == 1:
            add(p + "ple_key.weight", d, e, qt=quant)
            add(p + "ple_value.weight", e, e, qt=quant)
            for n in ("key", "query", "conv"):
                norm(p + f"ple_norm_{n}.weight", d)
            add(p + "ple_conv1d.weight", d, 4, std=0.4)
        if (il + 1) % 2:
            add(p + "attn_qkv.weight", ch, e, qt=quant)
            add(p + "attn_gate.weight", inner, e, qt=quant)
            add(p + "ssm_beta.weight", nv, e)
            add(p + "ssm_alpha.weight", nv, e)
            add(p + "ssm_out.weight", e, inner, qt=quant)
            add(p + "ssm_dt.bias", nv, std=1.0)
            add(p + "ssm_a", nv, std=0.2, mean=-1.0)
            add(p + "ssm_conv1d.weight", ch, 4, std=0.4)
            norm(p + "ssm_norm.weight", inner // nv)
        else:
            add(p + "attn_q.weight", heads * 2 * hd, e, qt=quant)
            add(p + "attn_k.weight", kv * hd, e, qt=quant)
            add(p + "attn_v.weight", kv * hd, e, qt=quant)
            add(p + "attn_output.weight", e, heads * hd, qt=quant)
            norm(p + "attn_q_norm.weight", hd)
            norm(p + "attn_k_norm.weight", hd)
            add(p + "indexer.k_proj.weight", idx_d, e, qt=quant)
            add(p + "indexer.q_proj.weight", idx_h * idx_d, e, qt=quant)
            norm(p + "indexer.k_norm.weight", idx_d)
            norm(p + "indexer.q_norm.weight", idx_d)
        add(p + "ffn_gate_inp.weight", experts, e)
        for n, a, b in (("gate", ff, e), ("up", ff, e), ("down", e, ff)):
            add(p + f"ffn_{n}_exps.weight", experts, a, b, qt=quant)
            add(p + f"ffn_{n}_shexp.weight", a, b, qt=quant)
        add(p + "ffn_gate_inp_shexp.weight", 1, e)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    first = sorted(pathlib.Path(path).parent.glob(pathlib.Path(path).stem + "*.gguf"))[0]
    return str(first)


def write_packed(outdir):
    """Yields one small qwen3 model per packed type, all codes random, with rows of several whole 256-weight blocks."""
    gguf.GGML_QUANT_SIZES[Extra.Q2_0] = (64, 18)
    e, ff, hd, heads = 512, 1024, 64, 8
    for i, (qt, fields, top) in enumerate(PACKED):
        rng = np.random.default_rng(1000 + i)
        elems, size = gguf.GGML_QUANT_SIZES[qt]
        path = pathlib.Path(outdir, f"packed-{i}.gguf")
        w = gguf.GGUFWriter(str(path), "qwen3")
        for k, v in (("block_count", 2), ("embedding_length", e), ("attention.head_count", heads), ("attention.head_count_kv", heads // 2),
                     ("attention.key_length", hd), ("feed_forward_length", ff)):
            w.add_uint32(f"qwen3.{k}", v)
        w.add_float32("qwen3.attention.layer_norm_rms_epsilon", 1e-6)
        w.add_float32("qwen3.rope.freq_base", 1e6)
        w.add_tokenizer_model("gpt2")
        w.add_tokenizer_pre("qwen2")
        w.add_token_list([f"t{j}" for j in range(VOCAB)])
        w.add_token_types([1] * VOCAB)
        w.add_token_merges(["t 0"])

        def add(name, rows, cols):
            n = cols // elems
            b = rng.integers(0, 256, (rows, n, size), dtype=np.uint8)
            d = (rng.uniform(0.2, 1.0, (rows, n, 2)) * top).astype(np.float16)
            if fields is None:  # IQ1_M: four bits in the top of each of four words
                bits = d[:, :, 0].view(np.uint16)
                for k in range(4):
                    b[:, :, 49 + 2 * k] = (b[:, :, 49 + 2 * k] & 0x0F) | ((bits >> (4 * k)) & 0xF).astype(np.uint8) << 4
            else:
                for k, at in enumerate(fields):
                    b[:, :, at:at + 2] = d[:, :, k:k + 1].copy().view(np.uint8)
            w.add_tensor(name, b.reshape(rows, n * size), raw_dtype=qt)

        def norm(name, n):
            w.add_tensor(name, rng.normal(1.0, 0.1, n).astype(np.float32))

        add("token_embd.weight", VOCAB, e)
        add("output.weight", VOCAB, e)
        norm("output_norm.weight", e)
        for il in range(2):
            p = f"blk.{il}."
            norm(p + "attn_norm.weight", e)
            norm(p + "ffn_norm.weight", e)
            norm(p + "attn_q_norm.weight", hd)
            norm(p + "attn_k_norm.weight", hd)
            add(p + "attn_q.weight", heads * hd, e)
            add(p + "attn_k.weight", heads // 2 * hd, e)
            add(p + "attn_v.weight", heads // 2 * hd, e)
            add(p + "attn_output.weight", e, heads * hd)
            add(p + "ffn_gate.weight", ff, e)
            add(p + "ffn_up.weight", ff, e)
            add(p + "ffn_down.weight", e, ff)
        w.write_header_to_file()
        w.write_kv_data_to_file()
        w.write_tensors_to_file()
        w.close()
        yield f"packed {qt.name}", str(path), VOCAB


def small_writer(path, arch, vocab=VOCAB, seed=0):
    """A writer with a small tokenizer, and functions that add a random matrix and a random norm."""
    rng = np.random.default_rng(seed)
    w = gguf.GGUFWriter(str(path), arch)
    w.add_tokenizer_model("gpt2")
    w.add_tokenizer_pre("qwen2")
    w.add_token_list([f"t{i}" for i in range(vocab)])
    w.add_token_types([1] * vocab)
    w.add_token_merges(["t 0"])

    def add(name, *shape, qt=None, std=0.06, mean=0.0):
        a = rng.normal(mean, std, shape).astype(np.float32)
        if qt is None:
            w.add_tensor(name, a)
        else:
            w.add_tensor(name, gguf.quants.quantize(a, qt), raw_dtype=qt)

    return w, rng, add, lambda name, n: add(name, n, std=0.1, mean=1.0)


def finish(w):
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()


def write_gemma4(path, *, quant=Q.Q8_0, shared=0, pl=0, experts=0, window=16, raw_values=False, seed=200):
    """A small gemma4 model: dense, with per-layer embeddings and shared keys and values, or with experts."""
    layers, e, heads, kv, vocab = 6, 96, 4, 2, 600
    swa = [True, True, False, True, True, False]
    ff = [128, 128, 128, 192, 192, 192] if pl else [544] * layers
    w, rng, add, norm = small_writer(path, "gemma4", vocab, seed)
    for k, v in (("block_count", layers), ("embedding_length", e), ("attention.head_count", heads), ("attention.sliding_window", window),
                 ("attention.key_length", 64), ("attention.key_length_swa", 32), ("context_length", 4096), ("attention.shared_kv_layers", shared),
                 ("embedding_length_per_layer_input", pl), ("expert_count", experts), ("expert_used_count", 3 if experts else 0),
                 ("expert_feed_forward_length", 64 if experts else 0)):
        w.add_uint32(f"gemma4.{k}", v)
    w.add_array("gemma4.attention.sliding_window_pattern", swa)
    w.add_array("gemma4.attention.head_count_kv", [kv] * layers)
    w.add_array("gemma4.feed_forward_length", ff)
    for k, v in (("attention.layer_norm_rms_epsilon", 1e-6), ("rope.freq_base", 1e6), ("rope.freq_base_swa", 1e4), ("final_logit_softcapping", 30.0)):
        w.add_float32(f"gemma4.{k}", v)
    add("token_embd.weight", vocab, e, qt=quant)
    norm("output_norm.weight", e)
    w.add_tensor("rope_freqs.weight", np.repeat(np.array([1.0, 8.0], np.float32), 16))
    if pl:
        add("per_layer_token_embd.weight", vocab, pl * layers, qt=quant)
        add("per_layer_model_proj.weight", pl * layers, e, qt=quant)
        norm("per_layer_proj_norm.weight", pl)
    for il in range(layers):
        p, hd = f"blk.{il}.", 32 if swa[il] else 64
        for n in ("attn_norm", "post_attention_norm", "ffn_norm", "post_ffw_norm"):
            norm(f"{p}{n}.weight", e)
        add(p + "attn_q.weight", heads * hd, e, qt=quant)
        norm(p + "attn_q_norm.weight", hd)
        if il < layers - shared:
            add(p + "attn_k.weight", kv * hd, e, qt=quant)
            norm(p + "attn_k_norm.weight", hd)
            if swa[il] or not raw_values:
                add(p + "attn_v.weight", kv * hd, e, qt=quant)
        add(p + "attn_output.weight", e, heads * hd, qt=quant)
        add(p + "ffn_gate.weight", ff[il], e, qt=quant)
        add(p + "ffn_up.weight", ff[il], e, qt=quant)
        add(p + "ffn_down.weight", e, ff[il], qt=quant)
        w.add_tensor(p + "layer_output_scale.weight", np.array([0.9 + 0.02 * il], np.float32))
        if pl:
            add(p + "inp_gate.weight", pl, e, qt=quant)
            add(p + "proj.weight", e, pl, qt=quant)
            norm(p + "post_norm.weight", e)
        if experts:
            for n in ("post_ffw_norm_1", "pre_ffw_norm_2", "post_ffw_norm_2"):
                norm(f"{p}{n}.weight", e)
            add(p + "ffn_gate_inp.weight", experts, e, std=0.5)
            add(p + "ffn_gate_inp.scale", e, std=0.1, mean=1.0)
            add(p + "ffn_gate_up_exps.weight", experts, 128, e, qt=quant)
            add(p + "ffn_down_exps.weight", experts, e, 64, qt=quant)
            add(p + "ffn_down_exps.scale", experts, std=0.1, mean=1.0)
    finish(w)
    return str(path)


def write_deepseek41(path, *, quant=Q.Q8_0, engram=True, clamp=2.0, shared=1, wide=False, seed=300):
    """A small deepseek41 model with window-only, one-to-one and two-to-one compressed layers."""
    a, layers, e, heads, hd, ql, og, ol = "deepseek41", 7, 64, 8, 64, 32, 4, 520 if wide else 32
    ff, experts, vocab = 96, 12, 600
    ratios, kv_layers, idx_layers, grams = [0, 0, 2, 2, 2, 1, 1], [2, 5], [2, 4, 5], [1, 4]
    w, rng, add, norm = small_writer(path, a, vocab, seed)
    for k, v in (("block_count", layers), ("embedding_length", e), ("attention.head_count", heads), ("attention.key_length", hd),
                 ("rope.dimension_count", 32), ("attention.q_lora_rank", ql), ("attention.output_group_count", og), ("attention.output_lora_rank", ol),
                 ("attention.sliding_window", 16), ("hyper_connection.count", 4), ("hyper_connection.sinkhorn_iterations", 20),
                 ("expert_count", experts), ("expert_used_count", 3), ("expert_feed_forward_length", ff), ("expert_shared_count", shared),
                 ("expert_gating_func", 4), ("rope.scaling.original_context_length", 65536),
                 ("attention.indexer.head_count", 2), ("attention.indexer.key_length", 16), ("attention.indexer.top_k", 512)):
        w.add_uint32(f"{a}.{k}", v)
    for k, v in (("attention.layer_norm_rms_epsilon", 1e-6), ("hyper_connection.epsilon", 1e-6), ("expert_weights_scale", 1.5), ("rope.freq_base", 1e4),
                 ("attention.compress_rope_freq_base", 16e4), ("rope.scaling.factor", 16.0), ("rope.scaling.yarn_beta_fast", 32.0), ("rope.scaling.yarn_beta_slow", 1.0)):
        w.add_float32(f"{a}.{k}", v)
    w.add_bool(f"{a}.expert_weights_norm", True)
    w.add_array(f"{a}.attention.compress_ratios", ratios)
    w.add_array(f"{a}.attention.kv_source_layers", kv_layers)
    w.add_array(f"{a}.attention.indexer.source_layers", idx_layers)
    w.add_array(f"{a}.swiglu_clamp_exp", [0.0, clamp] * layers)
    w.add_array(f"{a}.swiglu_clamp_shexp", [clamp, 0.0] * layers)
    if engram:
        sizes = [31, 37, 41, 43, 47, 53, 59, 61]
        w.add_array(f"{a}.ple.layers", grams)
        for k, v in (("ple.ngram_size", 3), ("ple.heads_per_ngram", 2), ("embedding_length_per_layer_input", 32), ("engram.pad_token_id", 1)):
            w.add_uint32(f"{a}.{k}", v)
        w.add_key_value(f"{a}.ple.layer_multipliers", [0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0x27D4EB2F165667C5, 0x85EBCA77C2B2AE63, 7],
                        gguf.GGUFValueType.ARRAY, sub_type=gguf.GGUFValueType.UINT64)
        w.add_array(f"{a}.ple.head_vocab_sizes", sizes)
        w.add_array(f"{a}.ple.head_offsets", [sum(sizes[:i]) for i in range(8)])
        w.add_key_value(f"{a}.engram.token_map", [-1 if i % 17 == 3 else i for i in range(vocab)], gguf.GGUFValueType.ARRAY, sub_type=gguf.GGUFValueType.INT32)
        add("per_layer_token_embd.weight", sum(sizes), 32, qt=quant, std=0.5)
    add("token_embd.weight", vocab, e, qt=quant)
    add("output.weight", vocab, e, qt=quant)
    norm("output_norm.weight", e)
    src = -1
    for il in range(layers):
        p = f"blk.{il}."
        norm(p + "attn_norm.weight", e)
        norm(p + "ffn_norm.weight", e)
        add(p + "attn_sinks.weight", heads, std=1.0)
        add(p + "attn_q_a.weight", ql, e, qt=quant)
        norm(p + "attn_q_a_norm.weight", ql)
        add(p + "attn_q_b.weight", heads * hd, ql, qt=quant, std=0.3)
        add(p + "attn_kv.weight", hd, e, qt=quant)
        norm(p + "attn_kv_a_norm.weight", hd)
        add(p + "attn_output_a.weight", ol * og, heads * hd // og, qt=quant)
        add(p + "attn_output_b.weight", e, og * ol, qt=quant)
        for s in ("attn", "ffn"):
            add(p + f"hc_{s}_fn.weight", 24, 4 * e, qt=quant)
            add(p + f"hc_{s}_base.weight", 24, std=0.5)
            add(p + f"hc_{s}_scale.weight", 3, std=0.1, mean=1.0)
        if il in kv_layers:
            add(p + "attn_compressor_kv.weight", hd, e, qt=quant)
            norm(p + "attn_compressor_norm.weight", hd)
            if ratios[il] == 2:
                add(p + "attn_compressor_gate.weight", hd, e, qt=quant)
            add(p + "indexer.attn_k.weight", 16, hd)
            norm(p + "indexer.k_norm.weight", 16)
        if il in idx_layers:
            add(p + "indexer.attn_q_b.weight", 32, ql)
            add(p + "indexer.proj.weight", 2, e)
        if engram and il in grams:
            add(p + "engram_kv.weight", 5 * e, 128, qt=quant)
            add(p + "engram_gate.weight", 4, e)
        add(p + "ffn_gate_inp.weight", experts, e, std=0.5)
        add(p + "exp_probs_b.bias", experts, std=0.1)
        for n, r, c in (("gate", ff, e), ("up", ff, e), ("down", e, ff)):
            add(p + f"ffn_{n}_exps.weight", experts, r, c, qt=quant)
            add(p + f"ffn_{n}_shexp.weight", *((r * shared, c) if n != "down" else (r, c * shared)), qt=quant)
    finish(w)
    return str(path)


def write_glm(path, *, quant=Q.Q8_0, top_k=512, seed=400):
    """A small glm5-next model: delta and latent attention layers, one dense layer, experts, and an unused NextN block."""
    a, layers, e, heads, hd = "glm5-next", 5, 64, 64, 128
    ff, ffe, experts, ql, kl, kd, vd, nih, ni, kp, vocab = 96, 64, 12, 32, 64, 32, 32, 2, 16, 4, 600
    delta, di = [True, False, True, False, False], heads * hd
    w, rng, add, norm = small_writer(path, a, vocab, seed)
    for k, v in (("block_count", layers), ("nextn_predict_layers", 1), ("embedding_length", e), ("attention.head_count", heads), ("feed_forward_length", ff),
                 ("leading_dense_block_count", 1), ("ssm.conv_kernel", 4), ("kda.head_dim", hd), ("attention.q_lora_rank", ql), ("attention.kv_lora_rank", kl),
                 ("attention.key_length_mla", kd), ("attention.value_length_mla", vd), ("attention.indexer.head_count", nih), ("attention.indexer.key_length", ni),
                 ("attention.indexer.top_k", top_k), ("attention.indexer.kpool", kp), ("context_length", 4096), ("hyper_connection.count", 4),
                 ("hyper_connection.sinkhorn_iterations", 20), ("expert_count", experts), ("expert_used_count", 3), ("expert_feed_forward_length", ffe),
                 ("expert_shared_feed_forward_length", ffe), ("expert_shared_count", 1), ("expert_gating_func", 2), ("expert_weights_norm", 1)):
        w.add_uint32(f"{a}.{k}", v)
    for k, v in (("attention.layer_norm_rms_epsilon", 1e-6), ("attention.layer_norm_epsilon", 1e-5), ("kda.gate_lower_bound", -4.0),
                 ("hyper_connection.epsilon", 1e-6), ("expert_weights_scale", 1.5)):
        w.add_float32(f"{a}.{k}", v)
    w.add_array(f"{a}.attention.head_count_kv", [0 if d else 1 for d in delta])
    w.add_array(f"{a}.swiglu_clamp_exp", [0.4] * layers)
    w.add_array(f"{a}.swiglu_clamp_shexp", [0.4] * layers)
    add("token_embd.weight", vocab, e, qt=quant)
    add("output.weight", vocab, e, qt=quant)
    norm("output_norm.weight", e)
    for il in range(layers):
        p = f"blk.{il}."
        norm(p + "attn_norm.weight", e)
        norm(p + "ffn_norm.weight", e)
        for s in ("attn", "ffn") if il < layers - 1 else ():
            add(p + f"hc_{s}_fn.weight", 24, 4 * e, qt=quant)
            add(p + f"hc_{s}_base.weight", 24, std=0.5)
            add(p + f"hc_{s}_scale.weight", 3, std=0.1, mean=1.0)
        if delta[il]:
            for n in "qkv":
                add(p + f"attn_{n}.weight", di, e, qt=quant)
                add(p + f"ssm_conv1d_{n}.weight", di, 1, 4, std=0.4)
            add(p + "attn_output.weight", e, di, qt=quant)
            add(p + "ssm_a", heads, std=0.2, mean=1.0)
            add(p + "ssm_beta.weight", heads, e)
            add(p + "ssm_dt.bias", di, std=1.0)
            for n in "fg":
                add(p + f"ssm_{n}_a.weight", hd, e, qt=quant)
                add(p + f"ssm_{n}_b.weight", di, hd, qt=quant)
            norm(p + "ssm_norm.weight", hd)
        else:
            add(p + "attn_q_a.weight", ql, e, qt=quant)
            norm(p + "attn_q_a_norm.weight", ql)
            add(p + "attn_q_b.weight", heads * kd, ql, qt=quant, std=0.3)
            add(p + "attn_kv_a_mqa.weight", kl, e, qt=quant)
            norm(p + "attn_kv_a_norm.weight", kl)
            add(p + "attn_k_b.weight", heads, kl, kd, qt=quant)
            add(p + "attn_v_b.weight", heads, vd, kl, qt=quant)
            add(p + "attn_output.weight", e, heads * vd, qt=quant)
            add(p + "indexer.attn_k.weight", ni, e)
            add(p + "indexer.attn_q_b.weight", nih * ni, ql)
            norm(p + "indexer.k_norm.weight", ni)
            add(p + "indexer.k_norm.bias", ni, std=0.1)
            add(p + "indexer.proj.weight", nih, e, std=0.5)
            add(p + "indexer_compressor_ape.weight", kp, ni, std=0.5)
            add(p + "indexer_compressor_gate.weight", ni, e, std=0.3)
        if il < 1:
            for n, r, c in (("gate", ff, e), ("up", ff, e), ("down", e, ff)):
                add(p + f"ffn_{n}.weight", r, c, qt=quant)
        else:
            add(p + "ffn_gate_inp.weight", experts, e, std=0.5)
            add(p + "exp_probs_b.bias", experts, std=0.1)
            for n, r, c in (("gate", ffe, e), ("up", ffe, e), ("down", e, ffe)):
                add(p + f"ffn_{n}_exps.weight", experts, r, c, qt=quant)
                add(p + f"ffn_{n}_shexp.weight", r, c, qt=quant)
        if il == layers - 1:
            add(p + "nextn.eh_proj.weight", e, 2 * e, qt=quant)
            for n in ("enorm", "hnorm", "shared_head_norm"):
                norm(p + f"nextn.{n}.weight", e)
    finish(w)
    return str(path)


def write_muse(path, *, quant=Q.Q8_0, window=16, pattern=None, cap=30.0, seed=500):
    """A small muse-glimmer model: gated attention, three layers with a window to one without."""
    a, layers, e, heads, kv, hd, ff, vocab = "muse-glimmer", 5, 96, 8, 2, 32, 544, 600
    w, rng, add, norm = small_writer(path, a, vocab, seed)
    for k, v in (("block_count", layers), ("embedding_length", e), ("feed_forward_length", ff), ("attention.head_count", heads), ("attention.head_count_kv", kv),
                 ("attention.key_length", hd), ("attention.value_length", hd), ("attention.sliding_window", window), ("context_length", 4096)):
        w.add_uint32(f"{a}.{k}", v)
    for k, v in (("attention.layer_norm_rms_epsilon", 1e-5), ("rope.freq_base", 1e4), ("logit_scale", 0.4)):
        w.add_float32(f"{a}.{k}", v)
    if cap:
        w.add_float32(f"{a}.final_logit_softcapping", cap)
    if pattern:
        w.add_array(f"{a}.attention.sliding_window_pattern", pattern)
    add("token_embd.weight", vocab, e, qt=quant)
    add("output.weight", vocab, e, qt=quant, std=0.5)
    norm("output_norm.weight", e)
    for il in range(layers):
        p = f"blk.{il}."
        for n in ("attn_norm", "post_attention_norm", "ffn_norm", "post_ffw_norm"):
            norm(p + n + ".weight", e)
        for n, r, c in (("attn_q", heads * hd, e), ("attn_k", kv * hd, e), ("attn_v", kv * hd, e), ("attn_gate", heads * hd, e),
                        ("attn_output", e, heads * hd), ("ffn_gate", ff, e), ("ffn_up", ff, e), ("ffn_down", e, ff)):
            add(p + n + ".weight", r, c, qt=quant)
        norm(p + "attn_q_norm.weight", hd)
        norm(p + "attn_k_norm.weight", hd)
    finish(w)
    return str(path)


# Families with a forward pass of their own.
OWN = {
    "gemma4 (Q8_0, dense)": (write_gemma4, dict()),
    "gemma4 (Q4_0, per-layer embeddings, shared keys and values)": (write_gemma4, dict(quant=Q.Q4_0, shared=3, pl=32)),
    "gemma4 (Q8_0, experts, values from keys)": (write_gemma4, dict(experts=10, raw_values=True)),
    "gemma4 (BF16, experts, per-layer embeddings)": (write_gemma4, dict(quant=Q.BF16, experts=10, pl=32, shared=3)),
    "deepseek41 (Q8_0)": (write_deepseek41, dict()),
    "deepseek41 (Q4_1, no n-grams, wide output groups)": (write_deepseek41, dict(quant=Q.Q4_1, engram=False, wide=True)),
    "deepseek41 (BF16, two shared experts, no limits)": (write_deepseek41, dict(quant=Q.BF16, shared=2, clamp=0.0)),
    "deepseek41 (Q5_1)": (write_deepseek41, dict(quant=Q.Q5_1)),
    "glm5-next (Q8_0)": (write_glm, dict()),
    "glm5-next (Q4_0, 16 rows read)": (write_glm, dict(quant=Q.Q4_0, top_k=16)),
    "glm5-next (BF16, 16 rows read)": (write_glm, dict(quant=Q.BF16, top_k=16)),
    "muse-glimmer (Q8_0)": (write_muse, dict()),
    "muse-glimmer (Q5_1, another pattern, no limit)": (write_muse, dict(quant=Q.Q5_1, pattern=[False, True, True, False, True], cap=0.0)),
    "muse-glimmer (BF16)": (write_muse, dict(quant=Q.BF16)),
}


def write_own(outdir):
    """Yields (name, path, vocabulary size) for the families that have a forward pass of their own."""
    for i, (name, (make, kw)) in enumerate(OWN.items()):
        yield name, make(pathlib.Path(outdir, f"own-{i}.gguf"), seed=200 + i, **kw), 600


def write_all(outdir):
    """Yields (name, path, vocabulary size) for each model, written to `outdir`."""
    cases = {
        "qwen3 (tied head, BF16)": dict(arch="qwen3", layers=2, quant=Q.BF16, own_head=False),
        "qwen3moe (Q4_0)": dict(arch="qwen3moe", layers=3, experts=8, used=3, quant=Q.Q4_0),
        "minicpm5_moe (Q8_0)": dict(arch="minicpm5_moe", layers=3, experts=8, used=2, dense=1, gate_fn=2, attn_gate=True, scale=1.5, shexp=FF),
        "flint (Q5_0, windows, sinks)": dict(arch="flint", layers=4, experts=6, used=2, dense=1, gate_fn=2, shexp=FF, sinks=True,
                                             swa=(4, [True, False, True, False]), rope=[True, False, True, False], quant=Q.Q5_0),
        "qwen35 (F16, M-RoPE)": dict(arch="qwen35", layers=4, delta=True, quant=Q.F16, sections=[6, 5, 5, 0]),
        "qwen35moe (Q8_0, shared expert)": dict(arch="qwen35moe", layers=4, delta=True, experts=8, used=3, shexp=FF, sh_gate=True, sections=[6, 5, 5, 0]),
        "qwen3next (Q4_1)": dict(arch="qwen3next", layers=4, delta=True, experts=8, used=3, shexp=FF, sh_gate=True, quant=Q.Q4_1),
    }
    for i, (name, kw) in enumerate(cases.items()):
        path = pathlib.Path(outdir, f"synthetic-{i}.gguf")
        build(path, seed=i, **kw)
        yield name, str(path), VOCAB
    for i, (name, kw) in enumerate({
        "qwen4exp (Q8_0, sparse attention)": {},
        "qwen4exp (Q4_0, 2 streams, dense attention, separate matrices)": dict(hc=2, top_k=4096, quant=Q.Q4_0, merged=False),
        "qwen4exp (Q8_0, in several files, 68 positions kept)": dict(top_k=68, parts=2),
    }.items()):
        yield name, write_qwen4(pathlib.Path(outdir, f"qwen4-{i}.gguf"), seed=100 + i, **kw), VOCAB


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for n, p, _ in [*write_all(out), *write_own(out)]:
        print(p, n)
