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

