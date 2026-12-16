# How to run the detection engine (log_parser.py)

**On Ubuntu** (reads the live, real-time alert log):
```bash
cd ~/detection
sudo python3 log_parser.py
```
`sudo` is required because `eve.json` is only readable by root.

**On Kali** (reads a copied snapshot, for when Ubuntu isn't reachable or
you want to work offline):
```bash
cd ~/Desktop/network-intrusion-detection-lab/detector
python3 log_parser.py
```
This expects `eve_alerts_sample.json` in the same folder.

**To refresh the Kali-side sample with the latest alerts from Ubuntu:**
```bash
# from Kali
ssh ubuntu@<ubuntu-ip> \
  "sudo grep '\"event_type\":\"alert\"' /var/log/suricata/eve.json" \
  > ~/Desktop/network-intrusion-detection-lab/detector/eve_alerts_sample.json
```
This pulls only alert-type lines directly (not the full multi-MB file),
so it stays small enough to commit to the repo.

**Output:** a printed list — `Found N alert(s):` followed by one line per
alert (timestamp, source IP, destination IP, signature, severity).
