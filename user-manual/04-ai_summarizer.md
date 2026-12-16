# How to run the AI summary (summarize.py)

## NOTE: Ollama model needs atleast 3-4 GB of RAM/memory to run, check with
```bash
free -h
```

Only runs on Kali — Ollama and the model are installed there, not on the
resource-constrained Ubuntu victim VM.

**Prerequisite — Ollama must be running:**
```bash
sudo systemctl status ollama --no-pager | head -n 5
```
If not active:
```bash
sudo systemctl start ollama
```

**Run it:**
```bash
cd ~/Desktop/network-intrusion-detection-lab/detector
python3 summarize.py
```

**What it needs to already exist in that folder:** `log_parser.py` and a
populated `eve_alerts_sample.json` (see `03-run-detection-engine.md` for
how to refresh it with current alerts).

**Output:** three sections — a technical summary, a plain-language
summary, and a recommended action — generated from whatever alerts are
currently in `eve_alerts_sample.json`.

**If it fails with `KeyError: 'response'`:** Ollama isn't running or the
model name doesn't match. Check:
```bash
ollama list
curl http://localhost:11434
```
