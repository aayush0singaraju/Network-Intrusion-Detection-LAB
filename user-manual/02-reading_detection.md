# How to watch detection live

Run on Ubuntu, in a separate terminal, before starting a scan from Kali.

**Human-readable, live alerts:**
```bash
sudo tail -f /var/log/suricata/fast.log
```

**Full structured alert log (what the detection engine reads):**
```bash
sudo grep '"event_type":"alert"' /var/log/suricata/eve.json | tail -n 20
```

**If no alerts appear during a scan:**
1. Confirm Suricata is running: `sudo systemctl status suricata --no-pager`
2. Confirm the scan actually reached Ubuntu:
   `sudo tcpdump -i ens33 -n tcp and src host <kali-ip>`
3. Remember the detection rule only fires on 15+ SYN packets from one
   source within 10 seconds — a slow-timing scan (`-T0`, `-T1`) or a
   deep scan (`-A`) may legitimately not trigger it. This isn't a bug.

**To edit the detection rule:**
```bash
sudo nano /var/lib/suricata/rules/local.rules
sudo suricata -T -c /etc/suricata/suricata.yaml -v   # test before restarting
sudo systemctl restart suricata
```
