# Hardware and AI models

## Kit laptop (v1 target): Dell Latitude 5320, refurbished
11th-gen Intel i5/i7, 16 GB RAM (soldered), Intel Iris Xe graphics (no separate GPU), 512 GB SSD, Ubuntu.
All speed and battery numbers below are estimates from benchmarks of the same chip. We will publish measured numbers from real units.

| Model | When | Speed (est.) | Good at | Weak at |
|---|---|---|---|---|
| Qwen3.5-4B (default) | everyday | 9–12 tok/s | answering from the offline library with citations, reading photos of labels and pages, summaries, many languages | facts it isn't given (it can make them up), long multi-step reasoning, math-heavy work |
| Qwen3.5-2B | on battery | 18–25 tok/s | quick answers, low power | depth and accuracy |
| Qwen3.5-9B | on wall or solar power | 5–7 tok/s | harder questions, better judgment | slow; drains the battery |

All three are Apache-2.0 (fine to preinstall on hardware we sell), read images as well as text, and support long documents.
Rule of thumb: a small model is a **librarian, not an oracle**. It is good when it searches the library first and quotes it; it is unreliable from memory alone. That's why Bugout Brain's AI always searches the library first (see ROADMAP: AI librarian).

Voice (Whisper speech-to-text + Piper text-to-speech) runs fine on this CPU; it does not need a bigger machine.

## Higher tier (idea)
A laptop with an AMD Ryzen AI Max+ 395 and 128 GB of shared memory runs Linux (so NOMAD works) and can hold ~100B-class open models, around 10–45 tok/s depending on model size. Much smarter answers, much higher price and power draw.

## The biggest open models (Kimi, GLM, DeepSeek)
Today's top open-weight models need hundreds of GB to over 1 TB of memory even when compressed. No laptop can run them. The smallest practical setup is a 512 GB Mac Studio-class desktop or a multi-GPU workstation: not a bug-out bag item, and Macs can't run NOMAD natively (it needs Debian Linux).
