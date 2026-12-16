# How to run a scan

Run from the `attacker/` folder, on Kali.

```bash
cd attacker
python3 nautomap.py <target-ip>
```

- `<target-ip>` must be in `config.json`'s `allowed_targets` list, or the
  scan is refused before anything is sent.
- You'll be prompted for:
  - **Scan type** (1 = TCP connect, 2 = SYN [needs `sudo`], 3 = UDP [needs
    `sudo`], 4 = version detection, 5 = aggressive)
  - **Timing** (0 = paranoid/slowest through 5 = insane/fastest; 3 is
    normal)
  - **Decoys / fragmentation** (y/n, both need `sudo`)
- For scan types 2/3/5 or decoys/fragmentation, run the whole command with
  `sudo` instead:
  ```bash
  sudo python3 nautomap.py <target-ip>
  ```

**Output:** a summary printed to the terminal, plus two saved files in
`attacker/reports/`: `scan_<timestamp>.xml` (Nmap's raw output) and
`scan_<timestamp>.json` (the parsed summary — target, status, open ports,
scan options used, start/end time).

**To add a new target to the allowlist:** edit `attacker/config.json`,
add the IP to `allowed_targets`, save.
