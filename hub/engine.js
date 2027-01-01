// What EmeraldStrata runs, and a reader for GGUF headers.
// The rules restate emerald/src/config.emerald, tokenizer.emerald and
// runtime_cpu.emerald in github.com/Thox-ai/EmeraldStrata.
// Copyright (c) 2026 THOX.ai LLC. RustingStrata License 1.0.

export const VERSION = '0.1.7';

// general.architecture values that run on the CPU.
export const RUNS = {
  qwen4exp: 'Qwen4', qwen35: 'Qwen3.5 to 3.8', qwen35moe: 'Qwen3.5 to 3.8 MoE', qwen3: 'Qwen3', qwen3moe: 'Qwen3 MoE', qwen3next: 'Qwen3-Next',
  minicpm5_moe: 'MiniCPM5 MoE', flint: 'Recursive Flint', gemma4: 'Gemma 4', deepseek41: 'DeepSeek V4.1',
  'muse-glimmer': 'Muse Glimmer', 'glm5-next': 'GLM-5.3-Flash',
};
// Of those, the ones that need an integer kernel for every large matrix.
const OWN = new Set(['gemma4', 'deepseek41', 'glm5-next', 'muse-glimmer']);
// Families the Rust original runs and this engine does not yet.
export const PLANNED = {
  mellum: 'Mellum 2.1', sensenova_loop: 'SenseNova-Loop',
  hy_v4_flash: 'Hy4', kolibri1: 'Kolibri', gigachat4: 'GigaChat 4', inkling2: 'Inkling 2', inkling2_loop: 'Inkling 2',
  raon1: 'Raon', nemochonk: 'NemoChonk', nemotron_h_moe: 'Nemotron Cascade', kazet: 'SparkV1', spark11: 'SparkV1.1',
};
// Transformers classes that llama.cpp converts to an architecture above.
export const CONVERTS = {
  Qwen4MoeForConditionalGeneration: 'qwen4exp', Qwen4MoeForCausalLM: 'qwen4exp', Qwen4ForConditionalGeneration: 'qwen4exp', Qwen4ForCausalLM: 'qwen4exp',
  Qwen4ExpForConditionalGeneration: 'qwen4exp', Qwen4ExpForCausalLM: 'qwen4exp',
  MiniCPM5MoEForCausalLM: 'minicpm5_moe', MiniCPM5MoeForCausalLM: 'minicpm5_moe', FlintForCausalLM: 'flint',
  Qwen3ForCausalLM: 'qwen3', Qwen3MoeForCausalLM: 'qwen3moe', Qwen3NextForCausalLM: 'qwen3next',
  Qwen3_5ForConditionalGeneration: 'qwen35', Qwen3_5ForCausalLM: 'qwen35',
  Qwen3_5MoeForConditionalGeneration: 'qwen35moe', Qwen3_5MoeForCausalLM: 'qwen35moe',
  Gemma4ForConditionalGeneration: 'gemma4', Gemma4ForCausalLM: 'gemma4', Gemma4UnifiedForConditionalGeneration: 'gemma4',
  DeepseekV41ForCausalLM: 'deepseek41', MuseGlimmerForConditionalGeneration: 'muse-glimmer', Glm5NextForConditionalGeneration: 'glm5-next',
};

// Every text family that llama.cpp b13849 converts: conversion/__init__.py, without its audio, OCR and draft models.
const LLAMA = new Set([
  ...'Afmoe AionInstruct Apertus1p5Text Apertus Arcee Arctic BaiChuan Baichuan BailingMoe BailingMoeV2 BailingMoeV3 Bamba Beam Bienenelfe1 BitNet Bitnet Bloom CodeShell CogVLM Cohere2 Cohere2Moe Cohere Dbrx DeciLM Deepseek DeepseekV2 DeepseekV32 DeepseekV3 DeepseekV41 DeepseekV4 DomynEdge Dots1 Dots3Note Dots3NoteText Ergo Ernie4_5 Ernie4_5_ Ernie4_5_Moe Exaone4 Exaone ExaoneMoE ExaoneMoe Falcon FalconH1 FalconMamba Flint GPTBigCode GPTNeoX GPTRefact Gemma2 Gemma3 Gemma3n Gemma4 Gemma Glm4 Glm4Moe Glm4MoeLite Glm GlmMoeDsa GptOss Granite GraniteMoe GraniteMoeHybrid GraniteMoeSWA GraniteMoeShared GraniteSWA GraniteSwitch Grok1 Grok GroveMoe HYV3 HYV4Flash HYV4 HrmText HunYuanDenseV1 HunYuanMoEV1 IQuestCoder Inkling2 Inkling2Loop InternLM2 InternLM3 Jais2 Jamba K2Horizon KORMo KimiLinear Kolibri1 LFM2 Laguna Lfm2 Lfm2Moe Lfm3 Limite Llama4 Llama MPT Maincoder Mamba2 Mamba Maple Mellum Metis16 MiMoV2Flash MiMoV2 MiniCPM3 MiniCPM5MoE MiniCPM5Moe MiniCPM MiniMaxM1 MiniMaxM2 MiniMaxM3Sparse MiniMaxText01 Ministral3 Mistral Mixtral Nanbeige Nemotron NemotronH NemotronHPuzzle OLMo Olmo2 Olmo3 Olmo Olmoe OpenELM Orion PLM PLaMo2 PLaMo3 PanguEmbedded Phi3 Phi PhiMoE Plamo2 Plamo3 Plamo Quark Qwen2 Qwen2Moe Qwen3 Qwen3Moe Qwen3Next Qwen3_5 Qwen3_5Moe Qwen4Exp Qwen4 Qwen4Moe RW RWKV6Qwen2 RWKV7 Raon1Mini Ricursive RuGPT3XL Rwkv6 Rwkv7 RwkvHybrid Sarashina2Vision SarvamMoE SeedOss SmallThinker SmolLM3 SolarOpen Spark2_5 StableLMEpoch StableLm Starcoder2 Step3p5 Talkie VLlama3 Xing4_0 Xverse Y2kSwa Youtu Zaya'.split(' ').map((x) => `${x}ForCausalLM`),
  ...'Apertus1p5 BailingMoeV3VL ChatGLM Dots3Note Exaone4_5_ Gemma3 Gemma3n Gemma4 Gemma4Unified Glm4v Glm4vMoe Glm5Next GlmLoop Granite4Vision HunYuanVL Inkling2 Inkling2Loop KimiK25 KimiK31 KimiK3 KimiVL Lfm3Vl Llama4 MageVL MiniCPMV4_6 MiniCPMV4_7 MiniMaxM3Sparse Mistral3 MistralLarge4 MuseGlimmer MuseSpark Qwen2VL Qwen2_5_VL Qwen3VL Qwen3VLMoe Qwen3_5 Qwen3_5Moe Qwen4Exp Qwen4 Qwen4Moe Step3p7 StepVL YoutuVL'.split(' ').map((x) => `${x}ForConditionalGeneration`),
  ...'GPT2 JAIS Mamba QWen'.split(' ').map((x) => `${x}LMHeadModel`),
]);
// Where a converted file runs: this engine, llama.cpp, or nowhere yet. `kept` is the 4-bit format that the maker's weights stay in, if any.
export const runsIn = (cls, kept = '') => {
  const arch = CONVERTS[cls];
  return RUNS[arch] && !(OWN.has(arch) && NO_FAST.has(kept)) ? 'emerald' : LLAMA.has(cls) ? 'llama' : '';
};
// A family name people can read: "MuseGlimmerForConditionalGeneration" is "Muse Glimmer".
const NAMES = { NemotronH: 'Nemotron 3', Lfm3: 'LFM3', Lfm2: 'LFM2', Glm: 'GLM', GptOss: 'gpt-oss', DeepseekV4: 'DeepSeek V4', DeepseekV41: 'DeepSeek V4.1', HYV4Flash: 'Hy4', Gemma4Unified: 'Gemma 4', Gemma4: 'Gemma 4', Inkling2: 'Inkling 2' };
export function familyName(cls) {
  if (RUNS[CONVERTS[cls]]) return RUNS[CONVERTS[cls]];
  const base = (cls ?? '').replace(/(Loop)?For(CausalLM|ConditionalGeneration)$|LMHeadModel$/, '');
  return NAMES[base] ?? (base.replace(/_/g, '.').replace(/([a-z])([A-Z])/g, '$1 $2') || 'This family');
}

const TYPES = {
  0: 'F32', 1: 'F16', 30: 'BF16', 43: 'F8_E4M3', 41: 'Q1_0', 42: 'Q2_0', 142: 'PQ2_0', 34: 'TQ1_0', 35: 'TQ2_0', 143: 'PTQ1_0', 144: 'TQ2_T', 145: 'TQK6', 146: 'TQK7',
  2: 'Q4_0', 3: 'Q4_1', 6: 'Q5_0', 7: 'Q5_1', 8: 'Q8_0', 9: 'Q8_1', 10: 'Q2_K', 11: 'Q3_K', 12: 'Q4_K', 13: 'Q5_K', 14: 'Q6_K', 15: 'Q8_K',
  16: 'IQ2_XXS', 17: 'IQ2_XS', 19: 'IQ1_S', 29: 'IQ1_M', 18: 'IQ3_XXS', 21: 'IQ3_S', 22: 'IQ2_S', 23: 'IQ4_XS', 20: 'IQ4_NL', 39: 'MXFP4', 40: 'NVFP4', 141: 'MXFP8',
};
const NO_FAST = new Set(['TQ1_0', 'TQ2_0', 'PTQ1_0', 'Q1_0', 'PQ2_0', 'Q8_1', 'Q8_K', 'MXFP4', 'NVFP4', 'TQ2_T', 'TQK6', 'TQK7']);
const PRE = new Set(['qwen35', 'qwen4', 'qwen2', 'joyai-llm', 'hy_v4', 'mellum2', 'flint', 'minicpm5', 'glm4', 'glm5', 'chatglm-bpe', 'inkling2', 'gigachat4', 'llama4', 'raon', 'tekken', 'tekken-num3']);

export function archVerdict(arch) {
  if (RUNS[arch]) return { ok: true, name: RUNS[arch] };
  if (PLANNED[arch]) return { ok: false, planned: true, name: PLANNED[arch] };
  return { ok: false, planned: false, name: arch || 'unknown' };
}

// The engine's answer for a parsed header: { ok, fast, reasons, name }.
export function judge(h) {
  const m = h.meta, reasons = [];
  const arch = m['general.architecture'];
  const a = archVerdict(arch);
  if (!a.ok) {
    reasons.push(a.planned ? `${a.name} models do not run yet. The family is on the list.` : `The model family "${a.name}" is not supported.`);
    return { ok: false, fast: false, reasons, name: a.name, arch, planned: a.planned };
  }
  const n = (k) => Number(m[`${arch}.${k}`] ?? 0);
  if (n('embedding_length_per_layer_input') > 0 && !h.tensors.some((t) => t.name === 'per_layer_token_embd.weight')) reasons.push('Its n-gram table is in another file. Choose a version that includes it.');
  if (n('pooling_type') > 0) reasons.push('It scores or indexes text instead of writing it, and EmeraldStrata only writes text.');
  if (n('expert_count') > 512) reasons.push('It has more than 512 experts.');
  if (Object.keys(m).some((k) => k.startsWith('prism.hadamard.'))) reasons.push('Its weights are Hadamard-rotated, which does not run yet.');
  const types = {};
  for (const t of h.tensors) types[TYPES[t.type] ?? `type ${t.type}`] = (types[TYPES[t.type] ?? `type ${t.type}`] ?? 0) + 1;
  const odd = Object.keys(types).filter((t) => t.startsWith('type ') || t === 'MXFP8');
  if (odd.length) reasons.push(`It has weights in a format the engine does not read (${odd.join(', ')}).`);
  if (!h.tensors.some((t) => t.name === 'token_embd.weight')) reasons.push('The file has no token embedding, so it is not a whole language model.');
  const tok = m['tokenizer.ggml.model'], pre = m['tokenizer.ggml.pre'];
  if (tok !== 'gpt2' && tok !== 'gemma4') reasons.push(`Its tokenizer kind "${tok ?? 'none'}" is not supported.`);
  else if (tok === 'gpt2' && !PRE.has(pre)) reasons.push(`Its text splitter "${pre ?? 'none'}" is not supported.`);
  const slow = Object.keys(types).filter((t) => NO_FAST.has(t));
  if (OWN.has(arch) && slow.length) reasons.push(`${a.name} files with ${slow.join(', ')} weights do not run yet. Choose another version of the model.`);
  return { ok: reasons.length === 0, fast: slow.length === 0, slow, types, reasons, name: a.name, arch };
}

// ---------------------------------------------------------------------------
// GGUF header reader over a growing buffer.
// ---------------------------------------------------------------------------

class NeedMore extends Error {}
const SIZE = { 0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8 };
const LIMIT = 1n << 53n;

export function parseHeader(buf) {
  const v = new DataView(buf.buffer, buf.byteOffset, buf.byteLength), dec = new TextDecoder();
  let p = 0;
  const need = (n) => { if (!(n >= 0) || p + n > v.byteLength) throw new NeedMore(); };
  const u32 = () => { need(4); const x = v.getUint32(p, true); p += 4; return x; };
  const u64 = () => { need(8); const x = v.getBigUint64(p, true); p += 8; if (x > LIMIT) throw new Error('This is not a valid GGUF file.'); return Number(x); };
  const str = () => { const n = u64(); need(n); const s = dec.decode(buf.subarray(p, p + n)); p += n; return s; };
  const val = (t) => {
    switch (t) {
      case 0: need(1); return v.getUint8(p++);
      case 1: need(1); return v.getInt8(p++);
      case 2: need(2); p += 2; return v.getUint16(p - 2, true);
      case 3: need(2); p += 2; return v.getInt16(p - 2, true);
      case 4: return u32();
      case 5: need(4); p += 4; return v.getInt32(p - 4, true);
      case 6: need(4); p += 4; return v.getFloat32(p - 4, true);
      case 7: need(1); return v.getUint8(p++) !== 0;
      case 8: return str();
      case 9: { // Arrays are skipped; only their length matters here.
        const et = u32(), n = u64();
        if (et === 8) for (let i = 0; i < n; i++) { const l = u64(); need(l); p += l; }
        else if (et === 9) for (let i = 0; i < n; i++) val(9);
        else { if (!SIZE[et]) throw new Error('This is not a valid GGUF file.'); need(n * SIZE[et]); p += n * SIZE[et]; }
        return { array: n };
      }
      case 10: return u64();
      case 11: need(8); p += 8; return Number(v.getBigInt64(p - 8, true));
      case 12: need(8); p += 8; return v.getFloat64(p - 8, true);
      default: throw new Error('This is not a valid GGUF file.');
    }
  };
  need(24);
  if (u32() !== 0x46554747) throw new Error('This is not a GGUF file.');
  const ver = u32();
  if (ver < 2 || ver > 3) throw new Error(`GGUF version ${ver} is not supported.`);
  const nt = u64(), nk = u64();
  const meta = Object.create(null), tensors = [];
  for (let i = 0; i < nk; i++) { const k = str(); meta[k] = val(u32()); }
  for (let i = 0; i < nt; i++) {
    const name = str(), nd = u32();
    if (nd > 8) throw new Error('This is not a valid GGUF file.');
    const dims = []; for (let j = 0; j < nd; j++) dims.push(u64());
    const type = u32(); u64();
    tensors.push({ name, dims, type });
  }
  return { meta, tensors, bytes: p };
}

// Read the header of the file at `url` in pieces, without the weights.
export async function readHeader(url, onProgress = () => {}, fetcher = fetch) {
  const MAX = 96 << 20;
  let buf = new Uint8Array(0), step = 2 << 20;
  for (;;) {
    const r = await fetcher(url, { headers: { Range: `bytes=${buf.length}-${buf.length + step - 1}` } });
    if (r.status !== 206 && !(r.status === 200 && buf.length === 0)) throw new Error(r.status === 401 || r.status === 403 ? 'This model asks for permission before you can read it.' : `Hugging Face answered ${r.status}.`);
    const part = new Uint8Array(await r.arrayBuffer());
    const total = Number((r.headers.get('content-range') ?? '').split('/')[1] || part.length);
    const next = new Uint8Array(buf.length + part.length); next.set(buf); next.set(part, buf.length); buf = next;
    onProgress(buf.length);
    try { return { ...parseHeader(buf), total }; } catch (e) {
      if (!(e instanceof NeedMore)) throw e;
      if (buf.length >= total) throw new Error('The file is cut short.');
      if (buf.length >= MAX) throw new Error('The file header is unusually large.');
      step = Math.min(step * 2, 16 << 20);
    }
  }
}
