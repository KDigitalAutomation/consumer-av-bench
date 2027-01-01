# Opportunity validation (2027-01-01)

## Relevant existing projects

| Project | Demonstrated focus |
| --- | --- |
| [Local AI Doctor](https://pypi.org/project/local-ai-doctor/) | General GPU/Python/runtime readiness and support diagnostics |
| [llmfit](https://github.com/AlexsJones/llmfit) | Hardware-fit recommendations for LLMs |
| [ComfyUI benchmark](https://github.com/Comfy-Org/comfyui-benchmark) | Workflow timing, VRAM and comparison inside ComfyUI |
| [VBench](https://github.com/Vchitect/VBench) | Video generation quality and prompt suites |
| [AVGen-Bench](https://github.com/microsoft/AVGen-Bench) | Joint audio-video quality and task evaluation |
| [WIDER-lipSync](https://github.com/itaim18/WIDER-lipSync) | Comparative talking-head evaluation |
| [Consumer GPU video generation](https://github.com/Lumi-node/consumer-gpu-video-gen) | Consumer-GPU inference/quantization and timing |
| [SGLang Omni roadmap](https://github.com/sgl-project/sglang-omni/issues/1120) | Documented demand for reproducible consumer GPU ASR/TTS testing |

These show that a generic diagnostics tool, video-quality benchmark or ComfyUI-only profiling tool would duplicate existing work. No absence-of-competitors or market-size claim is made.

The opportunity hypothesis is a small **cross-runtime evidence format and runner** with honest cold/warm timing, device memory, explicit reproducibility conditions, optional separate human review and a license-provenance record. Start with lip-sync/TTS/video and ordinary hardware on Windows. Do not compete with established visual metric implementations: interface with sufficiently licensed existing tools later, after measuring interest.

## Validate before expansion

1. Produce at least two comparable measured runs on the same legally redistributable neutral input; repeat each (minimum three runs per condition recommended).
2. Document real installation blockers, exact model versions and limitations. Distinguish measured from estimated and synthetic data.
3. Publish only after a privacy, license and scope review. Use a separate public repository if desired; no internal products or assets.
4. Seek feedback from authentic users who have the problem, not artificial engagement. Track independent reproducible submissions/uses and concrete bug reports before committing to a large product.
5. Contribute improvements upstream where a project already solves the same problem. Do not duplicate projects merely to generate contribution numbers.

No grant, adoption or commercial outcome is guaranteed. The intended value stands independently of any OSS incentive program.
