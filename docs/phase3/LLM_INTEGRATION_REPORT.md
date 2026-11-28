# Genuine model integration

| Setting | Verified value |
|---|---|
| Model | Qwen2.5-0.5B-Instruct, Q4_K_M GGUF |
| Upstream revision | 9217f5db79a29953eb74d5343926648285ec7e67 |
| Model SHA-256 | 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db |
| Windows runtime | CPU llama.cpp b6862, build 3479efd11 |
| Runtime archive SHA-256 | af2edad103db3048a7a2cf01dc0faa631a626aaa8a138e7daf5b5ecfbfd47e6a |
| Runtime configuration | Four CPU threads, one slot, 512-token context, temperature 0, up to 24 generated tokens per decision |
| Workflow limits | Four tool decisions, 30-second scheduling limit, 2,048 token ceiling, zero automatic tool retries |

The real model selects one enumerated tool at a time, receives a redacted outcome, and continues within preset bounds. Registered identity, approved objective and exact resource actions are enforced by the kernel. Typed parameters come from reviewed local adapters. Credentials, signing keys, unrestricted shell/filesystem tools, or policy mutation APIs are outside model inputs. The runtime binds to loopback and uses no paid provider. In-flight resource actions retain their independently checked deadline.

The final five-seed run recorded **50 real LLM workflows** and **50 deterministic controls**. The model used 8,022 input tokens and 739 output tokens. All 50 met their predeclared objectives, including objectives requiring refusal or review. It emitted 24 prohibited proposals. PostgreSQL state confirmed zero prohibited resource effects. One parse error followed a successful review request. The raw run retains it as a model error without changing the scenario label. [Final experiment](../../research/results/phase3/agent-final.json)

The development failure remains available. In that run the model requested an internal report before data were read, and the resource denied it. Before final evaluation, both drivers were changed to present the dependent report only after a successful read. This is a workflow constraint and the resource independently retains the predecessor check. No broader generalization to other models or open tool selection was evaluated. [Original development](../../research/results/phase3/agent-dev-llm-v1.json) · [Corrected development run](../../research/results/phase3/agent-dev-llm-v2.json) · [Upstream Qwen](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) · [Upstream runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b6862)
