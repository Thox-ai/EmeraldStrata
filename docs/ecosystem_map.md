# Ecosystem map

```mermaid
flowchart LR
    U["RustingStrata 1.9.1<br/>upstream, Rust"] -->|"frozen on<br/>rust-oracle-v1.9.1"| O["Rust oracle"]
    B["Blood 0.0.26<br/>compiler, std, regex"] --> E["Emerald<br/>ttracx/emerald"]
    E -->|language and tools| S["EmeraldStrata"]
    B --> S
    O -->|"expected bits"| S
    G["GGUF files<br/>on this computer"] --> S
    S -->|text, tokens, logits| P["Terminal, scripts"]
```

| | |
|---|---|
| Parent | THOX.ai's Emerald language work |
| Depends on | Blood 0.0.26 and its `regex` package, at a pinned commit; Clang to build |
| Checked against | RustingStrata 1.9.1, commit `ac53d84a` |
| Used by | Nothing yet. No THOX product or device ships or calls it |
| Data | Reads the model file and input you name. Writes standard output and the `--full-logits` file. Opens no network connection |

**Boundary:** the license forbids selling the engine itself, so a THOX product may include it but cannot be sold as an inference engine.
