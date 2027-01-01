# Consumer AV Bench (early alpha 0.1)

A local, model-agnostic evidence collector for **audio, lip-sync and video generation on consumer hardware**.

This is not another inference engine or a leaderboard of model claims. It helps developers reproduce and compare measured runs, including failures, with identical inputs and output specifications. The initial prototype focuses on portable reports, not automatic visual judgments. No network calls, accounts, API keys, model downloads, GPU purchases or dependencies are required by the collector itself. Python 3.10+ and FFprobe are sufficient to collect structural media evidence; NVIDIA memory sampling is optional.

## Quick demonstration

The following example generates only a synthetic visual test pattern without audio; it is **not an AI benchmark result**. FFmpeg and FFprobe must already be on PATH.

```sh
python examples/synthetic_demo.py
python avbench.py compare runs/demo-a.json runs/demo-b.json
```

The example creates a new local directory and refuses to overwrite results.

## Run your own benchmark

```sh
python avbench.py record --case public-demo-v1 --task lip-sync --model MODEL --revision VERSION --backend BACKEND --hardware "GPU + VRAM; RAM; driver/runtime" --run-type unknown --input reference.mp4 --input speech.wav --media runs/output.mp4 --report runs/result.json --run YOUR_EXECUTABLE YOUR_ARGUMENTS
```

Replace the arguments with your own trusted inference command; the tool never executes instructions from a report or downloads a model. Use a fresh media/report path per run. Optional `--nvidia` samples device-wide memory and reports the observed peak; it is not process-specific and may miss brief spikes. Reports record wall time (not only the renderer), output container metadata, input hashes, model/revision/backend/hardware label and failure status. An FFprobe inspection does not prove that the rendered content is correct.

```sh
python avbench.py compare runs/result-1.json runs/result-2.json
python -m unittest discover -s tests -v
```

Comparison refuses incomplete executions and mismatched input fingerprints, task, hardware labels, run type or output specification. It ranks **runtime only**, using medians and run counts. A fast run is not necessarily a good one. For fair comparisons follow [the evidence protocol](docs/protocol.md).

## First measured CPU baseline

See [German Piper text-to-speech benchmark](benchmarks/piper-cpu.md) for three real cold-process runs using a neutral public text. No GPU or avatar quality claims.

## Scope

- [Research and differentiation](docs/market.md)
- [Benchmark evidence protocol and release gate](docs/protocol.md)

The prototype currently has no bundled model, data, third-party weights, personal media or business workflows, and does not score lip-sync, image identity, gesturing or commercial license clearance. Native Windows and real GPU measurement remain to be verified. The newly authored collector code is released under the [MIT License](LICENSE); that license does not apply to third-party models, tools, datasets or media, which are not distributed here.

## Privacy

Everything stays local. The report excludes raw command lines, environment variables, paths, usernames, hostnames, raw logs, media tags, model weights and media itself. Explicit labels can still contain sensitive information, byte hashes can fingerprint inputs, and commands run with the operator's privileges. **Review all data and use only redistributable synthetic test inputs before sharing reports.** A subprocess may create files and processes outside the collector's control. The collector does not install software or execute a command until the operator explicitly supplies it. Do not execute arbitrary third-party examples. A timeout is not a guarantee of terminating child processes.
