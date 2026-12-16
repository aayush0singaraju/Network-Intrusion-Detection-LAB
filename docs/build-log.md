# Attack Simulation & Network Intrusion Detection Lab — Build Log

## Goal

Build a small, isolated lab that demonstrates both sides of network security:
offensive (an automated Nmap scanner) and defensive (a victim machine that
logs activity and an IDS that detects the scan). The project should show not
just that scanning works, but what evidence a scan leaves behind and how
that evidence changes with different scan techniques.

## Lab layout

- **Attacker:** Kali Linux, on VMnet8 (NAT), IP `192.168.223.129`
- **Victim:** Ubuntu Server (CLI only), on VMnet2 (custom host-only, pfSense LAN), IP `192.168.1.101`
- **Firewall / router:** pfSense, WAN on VMnet8 (`192.168.223.128`), LAN on VMnet2 (`192.168.1.1`), acts as DHCP server for the LAN side
- Kali sits *outside* pfSense; Ubuntu sits *inside*. Traffic from Kali to Ubuntu must pass through the firewall, which is a more realistic setup than putting both machines on the same side.

(diagram: docs/lab-diagram.png — draw boxes for Kali, pfSense, Ubuntu and the two VMnets)

## Stage 1: Network and firewall

**What I built:** Confirmed the existing pfSense lab layout (VMnet1 host-only,
unused here; VMnet2 custom host-only; VMnet8 NAT). Kept Kali on VMnet8
(outside the firewall) rather than moving it to Ubuntu's side, and instead
changed the pfSense WAN rule to allow Kali's traffic in.

**Why it's set up this way:** An attacker outside a firewall reaching a
protected victim inside is the realistic case. It also means the firewall
itself becomes an evidence source once logging is enabled, alongside the
victim's own logs and Suricata.

**pfSense WAN rule:** source = Kali's single IP, destination = Ubuntu's
single IP, protocol = any, all ports (not restricted to 22/80), with
logging enabled on the rule.

**How I verified it:**

```bash
ping -c 3 192.168.1.101 # from Kali — succeeded, ttl=63 (one hop = pfSense)
nc -zv 192.168.1.101 22 # from Kali — "open"
```
`ttl=63` instead of the usual 64 confirmed the ping crossed exactly one
router (pfSense), proving Kali's traffic really does pass through the
firewall rather than taking some other path.

**Problem hit later — lost connectivity after a reboot/snapshot:**
Kali could ping pfSense, and pfSense could ping both Kali and Ubuntu, but
Kali could not reach Ubuntu directly.
- *Cause:* Kali's routing table (`ip route`) had no entry for
  `192.168.1.0/24` — only a default route via VMware's NAT gateway
  (`192.168.223.2`), which doesn't know about the inside network. A route
  that had existed earlier was never made persistent, so it was lost on a
  restart.
- *How I found it:* compared `ip route` on Kali against pfSense's interface
  list; pfSense's WAN/LAN split and Ubuntu's own routing were both fine, so
  the problem had to be Kali's missing route.
- *Fix:* added a route and made it permanent:

```bash
sudo ip route add 192.168.1.0/24 via 192.168.223.128
sudo nmcli con mod <connection-name> +ipv4.routes "192.168.1.0/24 192.168.223.128"
sudo nmcli con up <connection-name>
```


## Stage 2: Victim logging

**Services running on Ubuntu:**
- SSH (`systemctl status ssh`) — logs to `/var/log/auth.log`
- Apache (`systemctl status apache2`) — logs to `/var/log/apache2/access.log`

**Example log line and what each field means:**
(paste one real line from each log here and annotate the fields —
source IP, timestamp, request/attempt, result)

**Watching logs live:** `sudo tail -f <logfile>` prints new lines as they
arrive, which is how I confirmed a `curl` from Kali produced an Apache
access line, and a deliberately wrong SSH login produced a "Failed
password" line in auth.log.

## Stage 3: Suricata

**What it is:** An IDS (intrusion detection system) — it watches network
traffic and raises alerts when traffic matches a rule, but doesn't block
anything itself.

**Setup:**
- Installed with `apt install suricata`, rules updated with `suricata-update`
- `HOME_NET` set to `[192.168.1.0/24]`
- Listening interface set to `ens33` (Ubuntu's real interface name, not the
  default `eth0`)

**My custom rule** (in `/var/lib/suricata/rules/local.rules`):

```bash
alert tcp any any -> $HOME_NET any (msg:"LAB possible port scan"; flags:S; detection_filter:track by_src, count 15, seconds 10; sid:1000001; rev:1;)
```

Read word by word: alert on TCP traffic to my network, only on
connection-opening packets (`flags:S` = SYN, the first packet of a TCP
handshake), when one source (`track by_src`) sends 15 or more of them
within 10 seconds. `sid` is the rule's unique ID.

### Problems and fixes

| What I saw | Cause | How I found it | Fix |
|---|---|---|---|
| No alerts at all on a 100-port scan | Only ports 22 and 80 were allowed through the pfSense rule, so most of the scan's packets never reached Ubuntu | Compared Nmap's `filtered` vs `closed` port counts, then confirmed with `tcpdump` | Widened the pfSense rule to allow all destination ports |
| `tcpdump` with a source-IP filter showed nothing | The filter used a placeholder IP instead of Kali's real address; separately, needed to confirm packets arrived at all | Ran `tcpdump` with no filter first (`-i any -n icmp`), saw real traffic and Kali's true source IP (`192.168.223.129`) | Reran with the correct IP in the filter |
| `Error: unknown rule keyword 'mag'` | Typo: `mag:"..."` should be `msg:"..."` | Suricata's own error names the bad keyword | Corrected to `msg:` |
| `Error: unknown rule keyword 'flag'` | Typo: `flag:S` should be `flags:S` | Same pattern — error names the exact word | Corrected to `flags:S` |
| Rule kept failing to load / `local.rules` not found | The rule had been added to `suricata.rules` (the big auto-downloaded file, which `suricata-update` overwrites), instead of `local.rules` (which didn't exist yet) | `suricata.log` showed the error "from file .../suricata.rules at line 103"; `ls` showed `local.rules` was missing | Deleted the bad line from `suricata.rules`, created `local.rules` with the correct rule, added `local.rules` to the `rule-files:` list in `suricata.yaml` |
| `af-packet: fanout not supported by kernel: ... cluster-id 99 already in use` | Misleading message — not a real kernel issue. The Suricata **service** was already running in the background and had claimed the network interface; running `suricata ...` by hand at the same time caused a clash | Realized two copies of Suricata were trying to use the same interface at once | Stopped the manual foreground run; used `systemctl restart suricata` plus `suricata -T` (test mode only, doesn't bind the interface) instead of launching a second live copy |

**Verified working:** running `nmap -sT -p 1-100 192.168.1.101` from Kali
while watching `sudo tail -f /var/log/suricata/fast.log` on Ubuntu produces
a `LAB possible port scan` alert naming the correct source IP.

## Stage 4: Packet captures

- Recorded a baseline (`baseline.pcap`): a few pings and a `curl` request —
  small file, only a handful of packets.
- Recorded the scan (`scan.pcap`): the same 100-port Nmap scan — much
  larger file, full of TCP handshakes.
- Reading a `-sT` scan's packets: SYN (Kali asks to connect) → SYN-ACK
  (Ubuntu agrees) → ACK (connection open) → RST (Kali immediately closes
  it). That open-then-instant-close pattern, repeated rapidly across many
  ports, is the signature Nmap leaves and what my Suricata rule counts.
- Copied both files to Kali with `scp` and opened `scan.pcap` in Wireshark,
  filtered on `tcp.flags.syn == 1 && tcp.flags.ack == 0` to isolate just the
  connection attempts.

(paste file sizes and the Wireshark "Displayed: N" count here)

## Stage 5: Python Nmap scanner

Built in three versions, each one a deliberate step up:

**v1 — proof of concept:** a script that just ran
`nmap -sT -p 1-100 <hardcoded target>` via Python's `subprocess.run` and
printed the result. Confirmed Python could drive Nmap at all, and that
running it triggered the same Suricata alert as a manual scan.
- *Bug hit:* `TypeError: ... unexpected keyword argument 'test'` — typo for
  `text=True`. Same lesson as the Suricata typos: read the error from the
  bottom up, and the tool usually names the exact wrong word.

**v2 — config file and allowlist:** moved the target and ports into
`config.json`, and added an `is_allowed()` check so the script **refuses to
scan anything not in `allowed_targets`**, before any packet is sent.
Verified with four cases: an allowed IP (scans normally), a random public
IP (refused), the subnet in CIDR notation (refused — allowlist requires an
exact match), and no argument at all (usage message). Also supports typing
the target at a prompt instead of as a command-line argument, with
`.strip()` to avoid a stray-space mismatch against the allowlist.
- *Design note:* chose a JSON config file over hardcoding or a plain
  `input()`-only flow because later stages (dashboard, detection engine)
  need to share the same list of lab IPs, and a scheduled/automated scan
  can't sit waiting on a keyboard prompt.

**v3 — saved reports:** scans now save to `-oX reports/scan_<timestamp>.xml`
(Nmap's native XML), which is parsed with `xml.etree.ElementTree` into a
plain dictionary (status, open ports, service names), then written out
again as `reports/scan_<timestamp>.json` alongside the original XML. Each
report also records scan start/end time and which options were used.
Verified by stopping Apache between two scans and comparing the resulting
JSON files — one lists port 80 open, the other doesn't.

## Stage 6: Interactive scan menu

Added `choose_scan_options()`, which prompts for:
- **scan type** — `-sT` (TCP connect, default, no root), `-sS` (SYN scan,
  needs sudo), `-sU` (UDP, needs sudo, slow)
- **timing template** — `-T0` (paranoid) through `-T5` (insane); `-T3` is
  Nmap's own default
- **evasion options** — decoy addresses (`-D RND:5`) and packet
  fragmentation (`-f`), both requiring sudo

**Detection vs. evasion test** (run with Suricata's `fast.log` open):

| Scan options | Alert raised? |
|---|---|
| `-sT -T3` (baseline) | |
| `-sS -T3` | |
| `-sT -T0` (paranoid) | |

## Stage 7: Detection engine (log_parser.py)

**What it does:** Reads Suricata's `eve.json` — its structured, JSON-Lines
alert log — and filters it down to just the alert events, extracting
timestamp, source IP, destination IP, signature, and severity into a clean
Python list.

**Why eve.json instead of fast.log:** fast.log is human-readable but not
reliably machine-parseable without fragile text-splitting. eve.json gives
every field already named and structured, which is what a script needs.

**Key detail:** eve.json is JSON Lines format, not one JSON document — each
line is read and parsed independently with `json.loads()` inside a loop,
not a single `json.load()` on the whole file.

**Problem hit — eve.json showed zero alerts despite fast.log working fine:**
- *Cause:* turned out to be nothing — a grep command was run before the
  relevant scan had actually happened, and a separate `-A` (aggressive)
  Nmap scan genuinely didn't trigger the rule, since its probing pattern
  (version/script detection) doesn't produce a fast burst of SYN packets
  the way a plain port sweep does. Once a proper `-sT -T4` scan was run and
  `eve.json` searched correctly, the alerts were there all along.
- *Lesson:* confirmed eve-log was correctly enabled in suricata.yaml
  (`enabled: yes`, `alert` present under `types:`) before assuming anything
  was broken — the config was fine the whole time.

**Verified working:**

sudo python3 log_parser.py

Output (on Ubuntu, reading the live file, and separately on Kali, reading
a copied sample):
*(paste your actual terminal output here — the "Found N alert(s)" list)*

## Stage 8: Local AI summarization layer (summarize.py)

**What it does:** Takes the structured alerts `log_parser.py` extracts and
sends them to a locally-run language model (via Ollama — no data leaves
the machine), producing three outputs: a technical summary for an analyst,
a plain-language summary for a non-technical reader, and a recommended
action.

**Architecture decision — why this doesn't run entirely on the victim
machine:** The Ubuntu victim VM has only ~1.6 GB RAM, not enough to run
even a small local model. Rather than oversizing the victim machine, alert
data is exported from Ubuntu (where Suricata and detection run) to Kali
(where the summarization step runs, alongside Ollama). This also reflects
a realistic separation of concerns: the monitored system stays lean and
focused on detection, while analysis happens on a separate workstation —
similar to how a SOC analyst's machine is separate from the systems being
watched.

**What this component is, and importantly, what it is not:** This script
performs no detection. Suricata and the custom rule already did that work.
This is a reporting/translation layer only — it explains alerts that
already exist, in two registers, for two different audiences. Framing it
as "AI-powered detection" would be inaccurate; it's an AI-powered
explanation layer sitting on top of deterministic detection.

**Prompt design:** The prompt gives the model a fixed three-section output
template (Technical / Plain Language / Recommended Action), explicit
instructions not to invent facts not present in the alert data, and
pre-computed counts (unique source/destination IPs) rather than asking the
model to count them itself, since small local models are more reliable
restating given numbers than calculating new ones.

**Problem hit — KeyError: 'response':**
- *Cause:* the Ollama service wasn't running on Kali at the time the
  script was run, so the HTTP response didn't contain the expected
  `"response"` field.
- *How found:* temporarily printed the raw response JSON before accessing
  `["response"]`, which would have shown Ollama's actual error.
- *Fix:* `sudo systemctl start ollama`, confirmed with
  `sudo systemctl status ollama` and `curl http://localhost:11434`, and
  `ollama list` to confirm the model name matched exactly what the script
  requested.

**Verified working end to end:**
