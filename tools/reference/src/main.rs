//! reference MODEL.gguf INPUT.json OUT.f32
//!
//! The logits of the Rust engine for a family with a forward pass of its own, on the CPU, as `score --full-logits`
//! writes them: after the prompt, and after each continuation token but the last. INPUT.json is `score`'s input.
//!
//! Copyright (c) 2026 THOX.ai LLC. Distributed under the RustingStrata License 1.0.
//! Uses RustingStrata by Vasyl Trefilov.
use anyhow::Context;
use rusting_strata::gguf::Gguf;
use std::io::Write;
use std::path::Path;

macro_rules! run {
    ($model:expr, $prompt:expr, $cont:expr, $out:expr) => {{
        let mut m = $model;
        let mut logits = m.prefill($prompt);
        for i in 0..$cont.len() {
            if i > 0 {
                logits = m.step($cont[i - 1]);
            }
            let bytes: Vec<u8> = logits.iter().flat_map(|v| v.to_le_bytes()).collect();
            $out.write_all(&bytes)?;
        }
    }};
}

/// The numbers of the array `key` in a flat JSON object.
fn ids(text: &str, key: &str) -> anyhow::Result<Vec<u32>> {
    let at = text.find(&format!("\"{key}\"")).with_context(|| format!("no {key}"))?;
    let from = at + text[at..].find('[').context("no array")? + 1;
    let to = from + text[from..].find(']').context("no end of array")?;
    text[from..to].split(',').map(str::trim).filter(|s| !s.is_empty()).map(|s| Ok(s.parse()?)).collect()
}

fn main() -> anyhow::Result<()> {
    let a: Vec<String> = std::env::args().collect();
    anyhow::ensure!(a.len() == 4, "usage: reference MODEL.gguf INPUT.json OUT.f32");
    // Its CPU path, also on a computer with a GPU.
    std::env::set_var("STRATA_DS_GPU", "0");
    std::env::set_var("STRATA_G4_CPU", "1");
    std::env::set_var("STRATA_GLM_CPU", "1");
    let text = std::fs::read_to_string(&a[2])?;
    let (prompt, cont) = (ids(&text, "prompt")?, ids(&text, "continuation")?);
    anyhow::ensure!(!prompt.is_empty() && !cont.is_empty(), "prompt and continuation must not be empty");
    let g = Gguf::open(Path::new(&a[1]))?;
    let arch = g.get("general.architecture")?.as_str().context("general.architecture")?.to_string();
    let mut out = std::fs::File::create(&a[3])?;
    match arch.as_str() {
        "gemma4" => run!(rusting_strata::gemma4::forward::Gemma4Model::new(&g)?, &prompt, &cont, out),
        "deepseek41" => run!(rusting_strata::deepseek::forward::DsModel::new(&g)?, &prompt, &cont, out),
        "glm5-next" => run!(rusting_strata::glm::forward::GlmModel::new(&g)?, &prompt, &cont, out),
        "muse-glimmer" => run!(rusting_strata::muse_glimmer::forward::MuseModel::new(&g)?, &prompt, &cont, out),
        other => anyhow::bail!("{other}: the `score` command of rustingstrata takes this family"),
    }
    Ok(())
}
