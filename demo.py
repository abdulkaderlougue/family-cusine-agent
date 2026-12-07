import os
from dotenv import load_dotenv
import requests

load_dotenv()

# Access environment variables
TOKEN = os.getenv("WHATSAPP_AGENT_TOKEN")
MY_NUMBER = os.getenv("MY_NUMBER")
USER_ID = os.getenv("USER_ID")

BASE_URL = "https://api.whatsapp.com/agent/v1/"
receive_url = f"{BASE_URL}updates?limit=50&timeout=15"
send_url = f"{BASE_URL}messages"


data = {
    "messaging_product": "whatsapp",
    "to": f"user:{USER_ID}",
    "type": "text",
    "text": { "body": "Welcome to the agent!" }
}

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}",
}

# res1 = requests.get(receive_url, headers=headers)
# print(res1.status_code, res1.text)
"""
{"object":"whatsapp_agent_platform",
"entry":[
    {"id":"<ID>",
    "changes":[{"field":"messages","value":{"messaging_product":"whatsapp",
    "contacts":[{"wa_id":"user:<USER_ID>"}],
    "messages":[{"from":"user:<USER_ID>",
        "id":"wamid.HBgONTM3NzMwMDczMzU0NzQVEgASGBQzQTM4RUNCRDVCODNFQjhFNEE1MQA=",
        "timestamp":"1796497982","type":"text","text":{"body":"Hello agent"}}],
    "statuses":[]}}]}],
"next_offset":6}
"""

response = requests.post(send_url, headers=headers, json=data)
print(response.status_code, response.text)

"""
{"messaging_product":"whatsapp",
"contacts":[{"input":"user:<USER_ID>","wa_id":"user:<USER_ID>"}],
"messages":[{"id":"wamid.HBgONTM3NzMwMDczMzU0NzQVEgARGBIwOTgwOTkwQjlBQTY4MDlFREYA"}]}
"""