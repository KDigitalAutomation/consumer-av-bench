# Evidence protocol 0.1

## Measurement
- Fix case ID, task, input order and input bytes, target duration, resolution, FPS, audio sample rate, machine and runtime settings.
- Record exact model identifier/version/revision, backend, precision, seed (if relevant), driver and runtime versions in the experiment notes (non-sensitive labels only).
- Cold: new process with model/cache state documented. Warm: model resident or prepared state, with cache conditions explicitly recorded. The current collector records the user-declared run type; it does not prove warm-state behavior.
- Record whole-command wall time, failures/timeouts and valid output metadata. Compare same output specifications and same hardware. Longer outputs are not necessarily comparable to shorter outputs.
- Memory sampling is optional, device-wide, and can miss brief peaks; never claim process-specific peak or precise GPU memory based on these samples alone.
- At least three repeated runs per condition; use median and count; do not rank incomplete executions.
- Separately document initialization, preprocessing, inference and encoding when a runner supplies these timings; never equate one internal phase with total wall time.

## Output quality
For now record a separate human review on an identical stimulus, blind to model name if possible. Use 1 (unusable) through 5 (excellent) for speech-to-mouth timing, facial identity, movement naturalness, absence of visual artifacts and audio clarity as applicable. Unknown/not applicable is null. Do not derive those scores from FFprobe. Add licensed independent metrics later, with algorithm/revision and domain limits recorded; do not merge incomparable metrics into one absolute ranking.

## Rights & publication gate
- Inputs must be synthetic or separately verified as redistributable. Do not use any actual company's internal code, identity, data or customer material.
- Record official model/code/weight/dataset/third-party licenses separately; differentiate permission to run a test, redistribution and commercial use of output. Unknown remains unknown.
- The collector does not upload data. Never publish raw logs, commands, environment variables, absolute paths, account details, usernames, private media or input hashes from private files. Review label text and any report metadata manually.
- Do not bundle weights or third-party assets. The MIT license covers only this newly authored tool code and accompanying documentation; rights for any external model/data must be assessed separately. Terms of distributed copies are not casually revocable.
- Before publishing any benchmark result: document reproducibility limits, privacy scan, source/license review and no secrets. Native Windows and real consumer GPU runs are planned validation targets, not claims about the existing CPU baseline.
