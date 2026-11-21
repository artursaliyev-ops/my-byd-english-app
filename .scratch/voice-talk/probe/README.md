# Talk Turn probe (throwaway, never merge)

For the ticket "Measure a Turn on the car with the offline stack", 2026-11-21.

- `partner.py`: the talk partner system prompt and the 10-case test set, run against a
  llama-server's OpenAI-compatible API. Logs time to first token, first clause, total and tok/s.
- `results-*.json`: raw replies and timings on the car.

How it ran: llama.cpp (master, 2026-11-21) built with NDK r30 for arm64
(`-march=armv8.2-a+dotprod+fp16`, static), pushed to `/data/local/tmp/talk` over ADB,
`taskset f0 llama-server -t 4 -tb 4 -c 4096`, `adb forward tcp:8080`, then
`python3 -I partner.py http://127.0.0.1:8080 <label>` on the Mac. BYD apps (dashcam,
cameras, voice assistant) were running, as in normal driving.
