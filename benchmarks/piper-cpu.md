# German TTS: first measured CPU baseline

This is a proof of the evidence collector, not a ranking of models or hardware. Three fresh Python processes ran on a virtualized Linux x86_64 CPU on 2027-01-01. No GPU was available. OS disk caches were not flushed, and hardware performance is not representative of a particular retail PC.

| Run | End-to-end wall (s) | WAV duration (s) | Real-time factor |
| --- | ---: | ---: | ---: |
| 1 | 1.024 | 8.185 | 0.125 |
| 2 | 0.679 | 8.185 | 0.083 |
| 3 | 0.571 | 8.185 | 0.070 |
| Median | 0.679 | 8.185 | 0.083 |

The output probe found mono PCM signed 16-bit audio at 22,050 Hz. Audio quality, intelligibility, and perceptual similarity were not evaluated; the WAVs and model weights are not redistributed. The individual sanitized JSON reports are included alongside this document. The hardware label is intentionally generic, so this is not a hardware performance claim.

## Reproduction
- Input: [public-tts-de.txt](../examples/public-tts-de.txt) (new neutral synthetic text).
- Piper 1.9.3; ONNX Runtime 1.32.0; CPU; separate OS process for each run.
- Model: de_DE-thorsten_emotional-medium; [versioned model card](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/thorsten_emotional/medium/MODEL_CARD). The actual local weights SHA-256: `c1764e652266cd6dcebf1b95c61973df5970a5f5272e94b655ff1ddf9a99d1ff`; config SHA-256: `92895b9e99f7cfc13f4a9879da615c3d6e0baa4d660e26d7b685abdd27a6d1d3`. Check the supplied checkpoint version and applicable model card before reuse.
- [Piper code license (GPL-3.0)](https://github.com/OHF-Voice/piper1-gpl); the original German training dataset is described as CC0 in the model card. The benchmark collector only invokes a separately installed tool as an executable and does not bundle Piper code, models or recordings. This document does not grant model or voice usage rights.

Install or locate Piper and its model separately if you choose to run this experiment. Set a path to your existing model. Explicitly create a local results directory. Each output path must be fresh. No outbound transfer occurs in the collector.

```sh
python avbench.py record --case public-tts-de-v1 --task tts --model piper-thorsten-emotional-medium --revision piper-1.9.3 --backend onnxruntime-cpu --hardware "YOUR NON-SENSITIVE HARDWARE DESCRIPTION" --run-type cold --input examples/public-tts-de.txt --media runs/tts-1.wav --report runs/tts-1.json --run python -m piper -m PATH_TO_MODEL -i examples/public-tts-de.txt -f runs/tts-1.wav -s 3 --noise-scale 0 --noise-w-scale 0
```

Repeat with distinct output/report filenames, keeping setup fixed. Compare results with `python avbench.py compare runs/tts-1.json runs/tts-2.json runs/tts-3.json`. New machine results are separate evidence and not directly comparable under the collector's strict same-environment comparison rule.

Next evidence target: real consumer GPU and Windows data for local video/lip-sync, not claimed here.
