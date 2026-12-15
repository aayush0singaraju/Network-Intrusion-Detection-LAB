import requests
from log_parser import read_alrts

def build_prompt(alerts):
	alert_Text = "\n".join(
		f" - {a['time']}: {a['src_ip']} -> {a['dest_ip']}, {a['signature']} (severity {a['severity']})"
		for a in alerts
	)
	unique_sources = len(ser(a['src_ip'] for a in alerts))
	unique_dests = len(set(a['dest_ip'] for a in alerts))

	return f"""You are a security a security analyst assistant. You will summarize intrusion detection alerts from a suricata IDS running in an isolated home lab(not a real production environment, and no real attackers).

RAW ALERT DATA ({len(alerts)} alerts, {unique_sources} unique source IP(s), {unique_dests} unique destination IP(s)):
{alert_text}

Rules:
 - Only state facts present in the data above. Do not guessas intent, attribution, or anything else not shown.
 - Do not invent IP addresses, counts or timestamps not in the data.
 - Keep each section to exactly the length specified.

Respond in exactly this format:

TECHNICAL SUMMARY (2-3 sentences for a security analyst):
<name the alert signatures fired , the source/destination pattern, and the volume/rate if relevant>

PLAIN LANGUAGE SUMMARY (few sentences for someone with 0 security background):
<explain what happened in simple everyday terms, state this occured in a private test lab, and not a real attack>

RECOMMENDED ACTION (few sentences):
<what a defender would normally do in response to this alert pattern, in a real production environment and context>
"""

def ask_local_model(prompt):
	response - requests.post(
		"http://localhost:11434/api/generate",
		json = {"model": "llama3.2:3b", "prompt": prompt, "stream": False},
	)
	return response.json()["response"]

if __name__ == "__main__":
	alerts = read_alerts("eve_alerts_sample.json")
	if not in alerts:
		print("No Alerts Found.")
	else:
		prompt = build_prompt(alerts)
		print(ask_local_model(prompt))


