import json

def read_alerts(filepath):
    alerts = []

    with open(filepath, "r") as f:
        for line in f:
            event = json.loads(line)

            if event.get("event_type") == "alert":
                alerts.append({
                    "time": event["timestamp"],
                    "src_ip": event["src_ip"],
                    "dest_ip": event["dest_ip"],
                    "signature": event["alert"]["signature"],
                    "severity": event["alert"]["severity"],
                })

    return alerts


if __name__ == "__main__":
    alerts = read_alerts("eve_alerts_sample.json")

    print(f"Found {len(alerts)} alert(s):")

    for a in alerts:
        print(f" [{a['time']}] {a['src_ip']} -> {a['dest_ip']}: {a['signature']} (severity {a['severity']})")
