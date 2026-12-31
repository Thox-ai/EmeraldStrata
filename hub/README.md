---
title: EmeraldStrata Model Check
emoji: 🟩
colorFrom: green
colorTo: gray
sdk: static
app_file: index.html
pinned: false
short_description: See if a model runs in EmeraldStrata, or convert one
license: other
license_name: rustingstrata-license-1.0
license_link: https://github.com/Thox-ai/EmeraldStrata/blob/main/LICENSE.md
hf_oauth: true
hf_oauth_expiration_minutes: 480
hf_oauth_scopes:
  - contribute-repos
  - jobs
tags:
  - gguf
  - emeraldstrata
---

# EmeraldStrata Model Check

Find a model on Hugging Face and see whether [EmeraldStrata](https://github.com/Thox-ai/EmeraldStrata) runs it. The page reads only the file's header, in your browser.

If a model has only its original weights, sign in and convert it. Any text family that llama.cpp b13849 converts is taken, including models released in 4-bit, which keep their weights. The work runs as a Hugging Face Job on your account, and the result goes to your profile. The job runs the new file first, in EmeraldStrata if it runs the family and in llama.cpp if not, and publishes nothing if that fails. The model page says which engine ran it.

The page asks for two permissions: to run Jobs, and to create repositories and manage the ones it created. It cannot see or change your other repositories. It has no server, and your sign-in stays in your browser and in the job you start.

Source, issues and the guide for contributors: [Thox-ai/EmeraldStrata, `hub/`](https://github.com/Thox-ai/EmeraldStrata/tree/main/hub).

Uses RustingStrata by Vasyl Trefilov.
