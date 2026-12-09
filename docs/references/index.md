---
title: References
description: Upstream code and documentation used for specific LychD implementation patterns.
icon: material/bookshelf
---

# References

Projects we consult for specific implementation patterns in LychD.

<!-- Use `## [Project](URL) - short reason`, with up to three words for the reason. -->

## [nono](https://github.com/nolabs-ai/nono) - Credential proxy

The standalone `nono proxy` can serve callers that run in their own sandbox. Its Rust reverse proxy maps a route to a configured provider and adds the upstream credential after checking the request. The [Portal proxy target](assimilation-targets.md#nono-proxy-portal-credentials) tracks what LychD could reuse. [Standalone proxy](https://github.com/nolabs-ai/nono/blob/ab24e1f671924442217aa5c95511be3d1dc7bc7c/docs/cli/features/networking.mdx#standalone-proxy-nono-proxy) · [Reverse proxy](https://github.com/nolabs-ai/nono/blob/ab24e1f671924442217aa5c95511be3d1dc7bc7c/crates/nono-proxy/src/reverse.rs)

## [Litestar Fullstack](https://github.com/litestar-org/litestar-fullstack) - Application and tooling

LychD's `Makefile` adapts its target layout and help formatting from Litestar Fullstack. Database settings follow its pattern of building an async SQLAlchemy configuration separately from Litestar plugin registration. [Upstream Makefile](https://github.com/litestar-org/litestar-fullstack/blob/1e88da3c6709c2290831f8a4657b9cb012bd72c3/Makefile) · [Database settings](https://github.com/litestar-org/litestar-fullstack/blob/1e88da3c6709c2290831f8a4657b9cb012bd72c3/src/py/app/lib/settings.py#L106-L155)

The ASGI factory defers server dependencies until startup. The core plugin registers HTTP components and CLI commands. A separate builder assembles the plugins in registration order. [ASGI factory](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/server/asgi.py#L9) · [Application core](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/server/core.py#L174) · [Plugin builder](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/server/plugins.py#L34)

The PostgreSQL queue uses the application's Advanced Alchemy configuration, following Fullstack's [queue backend setup](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/lib/settings.py#L233-L245).

The [Nexus file preview](../altar/nexus/index.md#file-preview) maps file errors to HTTP status codes. Vessel’s shared handler formats Problem Details responses and its exception logger records server failures. [Upstream error handling](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/lib/exceptions.py#L75-L120) · [Upstream exception logging](https://github.com/litestar-org/litestar-fullstack/blob/fb494592eaf707f237e96d253d84d73fe44367ad/src/py/app/lib/log.py#L171-L190)

??? note "Litestar Fullstack license"

    ```text
    The MIT License (MIT)

    Copyright (c) 2021, 2022, 2023, 2024, 2025 Litestar Org.

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.
    ```

## [llama.cpp](https://github.com/ggml-org/llama.cpp) - GGUF router

Reference for serving GGUF models and routing requests across models. [Server guide](https://github.com/ggml-org/llama.cpp/blob/67b9b0e7f6ce45d929a4411907d3c48ec719e81c/tools/server/README.md)

## [ExLlamaV3](https://github.com/turboderp-org/exllamav3) - EXL3 inference

Reference for the EXL3 model format and engine configuration. [Engine overview](https://github.com/turboderp-org/exllamav3/blob/26ca71a20a06e4a60bdeeb08c02b4229d277e082/README.md)

## [TabbyAPI](https://github.com/theroyallab/tabbyAPI) - ExLlama serving

Reference for serving ExLlama models behind an OpenAI-compatible API. [Server overview](https://github.com/theroyallab/tabbyAPI/blob/0158fb48d76546a6475d1d63f6cd5b90932d1d11/README.md)

## [SGLang](https://github.com/sgl-project/sglang) - Radix caching

Reference for prefix reuse in a model-serving runtime. [Runtime overview](https://github.com/sgl-project/sglang/blob/246b3c3eafde7c18748d3bdc6ecd4a65c51d7b7b/README.md)

## [vLLM](https://github.com/vllm-project/vllm) - Continuous batching

Reference for batching requests in a high-throughput model server. [Runtime overview](https://github.com/vllm-project/vllm/blob/75576c63be7e19fb15fe4c0da24c1a67b15da74b/README.md)
