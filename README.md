# Attack Simulation & Network Intrusion Detection System


## GOAL: Build a small, isolated lab that demonstrates both sides of network security:

    Offensive Security:
    Automated Nmap scanner
    
    Defensive Security:
    Victim Machine with and IDS (Intrusion Detection System) for logging activity.
    This project should demonstrate not only how scanning systems work, 
    but also what the scanning leaves behind and how it changes as our scans change.
    

## Tools used:

    - Vmware
    - Kali linux
    - Ubuntu (CLI)
    - Pfsense
    - Python 3
    - Nmap
    - Suricata
    - Tcpdump
    - Wireshark
    - Ollama3.2:3b
    

## Lab Layout:

    Attacker: 
    Kali Linux, on VMnet8 (NAT), IP 192.168.223.129
    
    Victim: 
    Ubuntu Server (CLI only), on VMnet2 (custom host-only, pfSense LAN), IP 192.168.1.101
    
    Firewall / router: 
    pfSense, WAN on VMnet8 (192.168.223.128), 
    LAN on VMnet2 (192.168.1.1), acts as DHCP server for the LAN side 
    
    Kali sits outside pfSense, Ubuntu sits inside. 
    Traffic from Kali to Ubuntu must pass through the firewall, 
    which is a more realistic setup than putting both machines on the same side.

    Ollama model running on Kali VM machine as a summarizer for parsed data.
    

## In this repository:

| Folder | Contents |
|---|---|
| `attacker/` | `nautomap.py` — the Python scanner, `config.json` — its allowlist and settings, `reports/` - attack reports in the form `scan.xml` and `scan.json` |
| `detection/` | `suricata_local_rule.md`, `log_parser.py`, `summarize.py`, `eve_alerts_sample.json` |
| `docs/` | `build-log.md` — the full, stage-by-stage build journal, including every bug hit and how it was found |
| `evidence/` | Sample scan output (JSON), and `.pcap` captures of a baseline vs. a scan, for inspection in Wireshark |


## The scanner:

`nautomap.py` wraps Nmap with:

- **An allowlist.** It refuses to scan any target not explicitly listed in
  `config.json` — scope control before anything is sent, same principle as
  a real life rules of engagement.
- **An interactive menu** for scan type (TCP connect, SYN, UDP, version,
  aggressive), timing template (`-T0` paranoid through `-T5` insane), and
  evasion options (decoy IPs, packet fragmentation).
- **Saved, timestamped reports** — every scan writes both the raw Nmap XML
  and a parsed JSON summary (open ports, services, start/end time, which
  options were used) to `reports/`.

```bash
python3 attacker/nautomap.py 192.168.1.101
```


## Detection:

Ubuntu runs Suricata with a custom rule:

```bash
alert tcp any any -> $HOME_NET any (msg:"LAB possible port scan"; flags:S; detection_filter:track by_src, count 15, seconds 10; sid:1000001; rev:1;)
```

Translation: alert when one source sends 15 or more TCP connection-opening
packets (SYNs) to this network within 10 seconds.


## Key finding: scan speed vs. detectability

The same scan, run with different Nmap timing templates against the same
rule, produces different outcomes:

| Scan | Alert raised? |
|---|---|
| `-sT -T3` (TCP connect, normal speed) | Yes |
| `-sS -T3` (SYN scan, normal speed) | Yes |
| `-sT -T0` (TCP connect, paranoid/slow) | No |

A slow scan can spread its probes out far enough that they never
hit the "15 in 10 seconds" threshold, the same detection logic that
catches a fast scan can miss a slower one. This is the central
trade-off the project set out to explore, and it's why detection thresholds
in real IDS systems are configured carefully rather than randomly.


## Full build log:

Every stage — network setup, firewall rules, a missing route that broke
connectivity after a reboot, three separate Suricata rule bugs, Python
bugs in the scanner, and how each was diagnosed is documented in
[`docs/build-log.md`](docs/build-log.md). It's written as a troubleshooting
journal the debugging process is just as important as the finished project.

See [`user-manual/`](user-manual/) for commands to run each component after setup.

See [`Home-Lab/`](Home-Lab/) for full in-depth guide to build a home lab with Pfsense.
