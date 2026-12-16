# Home Pentest Lab — Pfsense Firewall Setup

A simple home lab for practicing offensive security. An attacker machine (Kali) can only reach a target machine (Ubuntu) by going through a Pfsense firewall in the middle — the same basic shape as attacking a company from the outside into its internal network.

## Topology

```
[Home WiFi / Internet]
         │
   [VMware NAT network]           ← 192.168.223.0/24
         │
   ┌─────┴──────┐
   │            │
[Kali]      [Pfsense — WAN side]   ← attacker sits "outside"
                 │
          [Pfsense — LAN side]     ← the firewall/router in the middle
                 │
         [isolated network]        ← 192.168.1.0/24, invisible to the outside
                 │
            [Ubuntu victim]        ← target, hidden behind Pfsense
```

Pfsense sits in the middle and does two jobs: it's the firewall Kali has to get past, and it's the DHCP server that hands the victim machine its IP address.

---

## Step 1 — Download the ISOs

- Kali Linux ISO
- Ubuntu ISO
- Pfsense (Netgate) `.iso.gz` — needs to be unzipped to get the actual `.iso` file

---

## Step 2 — Set up virtual networks in VMware's Virtual Network Editor (VNE)

Create/confirm these networks:

| Network | Type | Notes |
|---|---|---|
| VMnet0 | Bridged | default, not used directly here |
| VMnet1 | Host-only | default |
| VMnet2 | Custom, host-only | DHCP disabled, "connect a host" unchecked — this is the isolated network the victim sits on |
| VMnet8 | NAT | this is the network Kali and Pfsense's "outside" side sit on |

**Why:** VMnet2 is a private network that nothing outside VMware can see. The victim machine goes here so it's genuinely hidden, not just sitting on your regular WiFi network.

---

## Step 3 — Assign network adapters to each VM

- **Kali** → Network Adapter set to **Custom: VMnet8**
- **Pfsense** → needs **two** adapters:
  - Adapter 1 → **VMnet8** (this becomes Pfsense's WAN / outside-facing side)
  - Adapter 2 → **VMnet2** (this becomes Pfsense's LAN / inside-facing side)
- **Ubuntu (victim)** → Network Adapter set to **Custom: VMnet2**

**Why two adapters on Pfsense:** a firewall/router needs to touch both networks at once — one leg outside (where Kali is), one leg inside (where the victim is) — so it can control what passes between them.

---

## Step 4 — Install the VMs

- Install Ubuntu normally.
- Install Pfsense — give it **1GB RAM, 1 CPU** (it's lightweight, doesn't need more).

---

## Step 5 — Assign Pfsense's interfaces

On the Pfsense console menu, choose **option 1** (Assign Interfaces):

```
Should VLANs be set up now? → n
WAN interface name → em0
LAN interface name → em1
Proceed? → y
```

**Note:** if you're shown a "VLAN capable interfaces" prompt first, just press Enter with nothing typed — that skips VLANs (you don't need them for this lab) and moves on to the WAN/LAN questions.

After this, the console should show:

```
WAN (wan) -> em0 -> v4/DHCP4: 192.168.223.x/24
LAN (lan) -> em1 -> v4: 192.168.1.1/24
```

**If LAN shows blank**, fix it manually — go to **option 2** (Set interface IP address), choose LAN, and set:

```
IPv4 address → 192.168.1.1
Subnet → 24
Enable DHCP server → y
Range → 192.168.1.100 to 192.168.1.199
```

**Common mixup here:** when it asks "Configure via DHCP?", for LAN you want to say **no** and type the IP manually (`192.168.1.1`). LAN is supposed to be the fixed address that *hands out* DHCP to the victim machine — not an address that receives DHCP itself. If you accidentally say yes to DHCP here, redo this step.

---

## Step 6 — Get into Pfsense's web admin panel from Kali

Pfsense blocks admin-panel access from the WAN side by default — this is a safety default, not a bug, so you have to open it up on purpose.

On the Pfsense console, press **8** to get a shell, then:

```bash
pfctl -d
```

This temporarily disables the firewall so you can get in. From Kali's Firefox, go to:

```
http://<Pfsense WAN IP>
```

(the WAN IP is the `192.168.223.x` address shown on the console) and log in.

Once logged in, add a permanent rule so you don't have to disable the firewall every time:

- **Firewall → Rules → WAN tab → Add**
- Action: **Pass**, Protocol: **Any**, Source: **Any**, Destination: **Any**
- **Save**, then **Apply Changes**

Back on the Pfsense console shell:

```bash
pfctl -e
exit
```

This re-enables the firewall — but now your new rule lets you back in.

**Important:** don't leave the firewall disabled for long. `pfctl -d` also turns off NAT, which means the victim machine loses internet access while it's off. The allow-all rule above is what lets you stay in without that side effect.

---

## Step 7 — Make Kali remember the route to the victim network

Kali needs to be told "to reach 192.168.1.0/24, send traffic through Pfsense's WAN address." A route added by hand disappears when Kali reboots, so you make it a permanent system service instead.

```bash
sudo nano /etc/systemd/system/lab-route.service
```

Paste this in:

```ini
[Unit]
Description=Static route to Pfsense LAN for lab
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/sbin/ip route replace 192.168.1.0/24 via <Pfsense WAN IP>
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now lab-route.service
```

**Why `route replace` and not `route add`:** `replace` works whether or not the route already exists, so it won't error out every time Kali boots. `add` would fail if the route is already there from a previous session.

---

## Step 8 — Get an IP address onto the Ubuntu victim machine

Newer Ubuntu installs don't come with `dhclient` pre-installed, so you can't just ask Pfsense for an IP right away. Workaround: give it a temporary manual IP first, just long enough to install the missing tool.

```bash
# find your interface name first
ip a

# give yourself a temporary static IP
sudo ip addr add 192.168.1.50/24 dev <interface>
sudo ip route add default via 192.168.1.1
echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf

# now you have internet, install the DHCP client
sudo apt update && sudo apt install isc-dhcp-client -y

# drop the temporary IP and get a real one from Pfsense instead
sudo ip addr del 192.168.1.50/24 dev <interface>
sudo dhclient <interface>
```

---

## Step 9 — Confirm everything works

From Kali:

```bash
ping -c 3 192.168.1.1          # can Kali reach Pfsense's LAN side?
ping -c 3 <Ubuntu victim IP>    # can Kali reach the victim through Pfsense?
```

From Ubuntu, check it can reach Pfsense too:

```bash
ping -c 3 192.168.1.1
```

If all of these reply, the full chain works: **Kali → Pfsense → isolated victim network.**

---

## Troubleshooting log — issue 1

After getting everything configured, I went back into the Virtual Network Editor, re-selected the network interfaces for each VM, and rebooted all three VMs in order (Kali → Pfsense → Ubuntu).

**What to check after a reboot like this:**
- Re-run `ip a` on each VM — adapters sometimes come back with no IP after VM settings get touched and the machine restarts.
- `ip route` on Kali — confirm the `192.168.1.0/24 via <Pfsense IP>` route is still there (the systemd service from Step 7 should reapply it automatically, but worth checking).
- On Pfsense's console, confirm WAN and LAN still show the correct IPs — sometimes re-touching adapter settings in VMware can shuffle which adapter Pfsense thinks is which.
- Ping Pfsense's LAN IP (`192.168.1.1`) from both Kali and Ubuntu as the first sanity check before testing anything further — it tells you immediately which side of the connection is broken.
---

## Issue 2 — Kali Unable to Ping Ubuntu After Restart

After restarting the homelab, Kali Linux was unable to ping the Ubuntu machine, despite both machines being able to communicate with Pfsense.

### Troubleshooting

Checked connectivity:

- Kali → Pfsense: Successful
- Ubuntu → Pfsense: Successful
- Pfsense → Kali: Successful
- Pfsense → Ubuntu: Successful
- Kali → Ubuntu: Failed

Checked Kali's routing table:

    ip route

Discovered that Kali was missing a route to the Ubuntu network (`192.168.1.0/24`) through Pfsense.

### Temporary Fix

Added a static route to direct traffic destined for the Ubuntu network through Pfsense's WAN IP:

    sudo ip route add 192.168.1.0/24 via 192.168.223.128

Verified the route:

    ip route get 192.168.1.191

Expected output should show:
- `via 192.168.223.128` → Pfsense WAN IP
- `src <Kali-IP>` → Kali's source IP

Tested connectivity:

    ping 192.168.1.191

**Result:** Successful.

### Permanent Fix — NetworkManager

The temporary route would disappear after restarting Kali. Used NetworkManager (`nmcli`) to make the route persistent.

**1. Identify the network connection:**

    nmcli con show

**2. Add the persistent static route:**

    sudo nmcli con mod "Wired connection 1" +ipv4.routes "192.168.1.0/24 192.168.223.128"

**3. Reactivate the connection:**

    sudo nmcli con up "Wired connection 1"

**4. Verify the configuration:**

    ip route
    ip route get 192.168.1.191
    ping 192.168.1.191

### Outcome

- Restored connectivity between Kali and Ubuntu.
- Configured a persistent static route through Pfsense.
- Confirmed successful communication between the two networks.

**Key Takeaway:** A machine can communicate with its gateway but still lack the routing information required to reach another subnet. Checking the routing table is an important first step when troubleshooting inter-network connectivity.
 

## Quick reference

| Thing | Value |
|---|---|
| Pfsense WAN IP (reach from Kali) | shown on Pfsense console, e.g. `192.168.223.x` |
| Pfsense LAN IP (gateway for victim) | `192.168.1.1` |
| DHCP range for victim machines | `192.168.1.100` – `192.168.1.199` |
| Toggle Pfsense firewall | console → `8` (shell) → `pfctl -d` / `pfctl -e` |
| Check Kali's permanent route | `systemctl status lab-route.service` / `ip route` |
