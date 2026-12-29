# EmeraldStrata — Quickstart

Five minutes from zero to a running oracle engine, plus a first look at the Emerald rewrite. Commands below were verified against the upstream v1.9.1 tree in this repository; the Emerald steps are inspection only (no Emerald compiler exists yet).

## 1. Clone

```bash
git clone https://github.com/Thox-ai/EmeraldStrata.git
cd EmeraldStrata
```

## 2. Run the Rust oracle (works today)

```bash
cargo build --release        # Rust 2024 edition, rust >= 1.95
./target/release/rustingstrata --help
./target/release/rustingstrata --model /path/to/model.gguf info
./target/release/rustingstrata --model /path/to/model.gguf chat --gpu
./target/release/rustingstrata serve --model /path/to/model.gguf   # http://127.0.0.1:8080
```

The pristine upstream state is also pinned for parity work:

```bash
git checkout rust-oracle-v1.9.1
```

GPU notes: `--gpu` picks CUDA when it loads, else Vulkan. `--backend cuda|vulkan|hip` chooses explicitly. First CUDA run compiles kernels (~15 s upstream) and caches them.

## 3. Look at the Emerald rewrite

```bash
cat emerald/package.emerald
sed -n '1,60p' emerald/src/sampling.emerald    # complete port of src/sampling.rs
sed -n '1,60p' emerald/src/config.emerald      # summarised-but-faithful; header lists elisions
cat docs/EMERALD_REWRITE_SPEC.md               # module map, phases, parity gates
```

## 4. When a Blood toolchain is available (Phase 1 finish gate, not yet run)

Emerald Phase 1 uses the upstream Blood 0.0.26 toolchain and syntax; commands run as `blood`, not `emerald`:

```bash
blood --version
blood check    # over the emerald/ tree — NOT yet run; current state is syntax-spec-only
blood lint
blood test
```

Do not report these as passing until they have actually run and been recorded in `.agents/HANDOFF.md`.

## Next

- Full guide: `docs/USER_GUIDE.md`
- Development: `docs/DEVELOPMENT.md`
- Upstream oracle usage reference: `docs/USAGE.md`
