import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path


def load_config(path):
    with open(path) as f:
        return json.load(f)


def is_allowed(target, config):
    return target in config["allowed_targets"]


def choose_scan_option():
    scans = {"1": "-sT", "2": "-sS", "3": "-sU", "4": "-sV", "5": "-A"}

    print("Scan Type:")
    print(" 1 - TCP scan (Default Scan)")
    print(" 2 - SYN scan (Stealth, needs sudo)")
    print(" 3 - UDP scan (Slow, needs sudo)")
    print(" 4 - Version scan (Version detection)")
    print(" 5 - Aggressive scan (Scans for everything, Highly detectable)")

    scan_choice = input("Choose [1]: ").strip() or "1"
    scan_flag = scans.get(scan_choice, "-sT")

    print("\nTiming (Accuracy vs Speed):")
    print(" 0 - Paranoid (One probe every 5 minutes)")
    print(" 1 - Sneaky (One probe every 15 seconds)")
    print(" 2 - Polite (Uses less bandwidth, one probe every 0.4 seconds)")
    print(" 3 - Normal (default, adjusts speed based on network latency)")
    print(" 4 - Aggressive (Fast, caps probe timeouts at 1.25 seconds)")
    print(" 5 - Insane (Maximum speed, caps probe timeouts at 0.3 seconds)")

    time_choice = input("Choose 0-5 [3]: ").strip() or "3"
    if time_choice not in "012345":
        time_choice = "3"
    time_flag = f"-T{time_choice}"

    extra_flags = []
    if input("\nUse decoy addresses? (y/n): ").strip().lower() == "y":
        extra_flags += ["-D", "RND:5"]
    if input("Fragment packets? (y/n): ").strip().lower() == "y":
        extra_flags.append("-f")

    return [scan_flag, time_flag] + extra_flags


def scanner(target, ports, extra_opts, xml_path):
    command = ["nmap"] + extra_opts + ["-p", ports, "-oX", str(xml_path), target]
    print("Running:", " ".join(command))

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode != 0:
        print("Nmap encountered an error:")
        print(result.stderr)
        sys.exit(1)


def parse_xml(xml_path):
    root = ET.parse(xml_path).getroot()
    host = root.find("host")
    if host is None:
        return {"status": "down", "open_ports": []}

    status = host.find("status").get("state")
    open_ports = []
    for port in host.findall("ports/port"):
        if port.find("state").get("state") == "open":
            service = port.find("service")
            open_ports.append({
                "port": int(port.get("portid")),
                "protocol": port.get("protocol"),
                "service": service.get("name") if service is not None else "unknown",
            })
    return {"status": status, "open_ports": open_ports}


def print_summary(result, xml_path, json_path):
    print("================================")
    print("       NMAP AUTOMATER")
    print("================================")
    print(f"Target: {result['target']}")
    print(f"Status: {result['status']}")
    print()
    print("Open ports:")
    for p in result["open_ports"]:
        print(f"  Port {p['port']}/{p['protocol']} - {p['service']}")
    if not result["open_ports"]:
        print("  none found")
    print()
    print(f"Started: {result['start']}")
    print(f"Ended:   {result['end']}")
    print()
    print("Results saved:")
    print(f"  {xml_path}")
    print(f"  {json_path}")


def main():
    config = load_config("config.json")

    if len(sys.argv) != 2:
        print("Usage: python3 nmap_automater.py <target-ip>")
        sys.exit(1)

    target = sys.argv[1]

    if not is_allowed(target, config):
        print(f"Refusing to scan {target}: not in allowed targets.")
        sys.exit(1)

    extra_opts = choose_scan_option()

    report_dir = Path("reports")
    report_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    xml_path = report_dir / f"scan_{stamp}.xml"
    json_path = report_dir / f"scan_{stamp}.json"

    start = datetime.now()
    scanner(target, config["ports"], extra_opts, xml_path)
    end = datetime.now()

    result = parse_xml(xml_path)
    result["target"] = target
    result["ports_scanned"] = config["ports"]
    result["nmap_options"] = extra_opts
    result["start"] = start.isoformat(timespec="seconds")
    result["end"] = end.isoformat(timespec="seconds")

    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)

    print_summary(result, xml_path, json_path)


main()
