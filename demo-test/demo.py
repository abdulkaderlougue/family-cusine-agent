import os
from dotenv import load_dotenv
import requests
from anthropic import Anthropic
import logging

# logger = logging.basicConfig(filename='myapp.log', datefmt='')
logger = logging.getLogger(__name__)

# .basicConfig(filename='myapp.log'

load_dotenv()

client = Anthropic()
anthropic_model = "claude-haiku-5-5"
# Access environment variables
TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_USER_ID = os.getenv("WHATSAPP_USER_ID")

BASE_URL = "https://api.whatsapp.com/agent/v1/"

send_url = f"{BASE_URL}messages"

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}",
}


def send_msg_to_whatsapp(message: str, context: object =None)-> list[object]:
    """
    Send message to whatsapp
    message: the message to be sent (str)
    context: the whatsapp msg to reply, the context is an object of the message id i.e {'message_id':'wamid.'}
    return: a list of object or empty if failed to send msg
    """
    payload = {
        "messaging_product": "whatsapp",
        "to": f"user:{WHATSAPP_USER_ID}",
        "type": "text",
        "text": { "body": message },
     
    }
    if context:
        payload["context"] = context

    msg_ids = []
    try:
        response = requests.post(send_url, headers=headers, json=payload)
        # print(response.text)
        if response.status_code in [200, 201]:
            logger.info("Whatsapp message sent successfully!")
            print("Whatsapp message sent successfully!")
            msg_ids = response.json()["messages"]
        else:
            logger.error(f"ERROR: {response.json().error}")
            print(f"ERROR: {response.text}")
             
    except Exception as e:
        logger.exception(f"{e}")
        logger.error("Failed to send whatsapp message!")
        print("Failed to send whatsapp message!")

    return msg_ids

def receive_whatsapp_msg(offset: int = None, limit: int = 50, timeout=25):
    receive_url = f"{BASE_URL}updates?{'offset='+offset if offset else ''}&limit={limit}&timeout={timeout}"
    try:
        res = requests.get(receive_url, headers=headers)
        print(res.text)
        # if res.status_code == 200:
        if res.text:
            print(f"Received msg from whatsapp with next offset {res.json()['next_offset']}")
    except Exception as e:
        print(e)
# res1 = requests.get(receive_url, headers=headers)
# print(res1.status_code, res1.text)

"""
{"object":"whatsapp_agent_platform",
"entry":[
    {"id":"<ID>",
    "changes":[{"field":"messages","value":{"messaging_product":"whatsapp",
    "contacts":[{"wa_id":"user:<WHATSAPP_USER_ID>"}],
    "messages":[{"from":"user:<WHATSAPP_USER_ID>",
        "id":"wamid.HBgONTM3NzMwMDczMzU0NzQVEgASGBQzQTM4RUNCRDVCODNFQjhFNEE1MQA=",
        "timestamp":"1796497982","type":"text","text":{"body":"Hello agent"}}],
    "statuses":[]}}]}],
"next_offset":6}
"""

# response = requests.post(send_url, headers=headers, json=data)
# print(response.status_code, response.text)

"""
{"messaging_product":"whatsapp",
"contacts":[{"input":"user:<WHATSAPP_USER_ID>","wa_id":"user:<WHATSAPP_USER_ID>"}],
"messages":[{"id":"wamid.HBgONTM3NzMwMDczMzU0NzQVEgARGBIwOTgwOTkwQjlBQTY4MDlFREYA"}]}
"""

# -----------------------------
health_url="http://127.0.0.1:8000/health"
meal_url="http://127.0.0.1:8000/api/v1/dishes"

# res = requests.get(meal_url)
# print(res.json())

# --------------- LLM
def chat(messages, system_prompt=None):
    params = {
        "model": anthropic_model,
        "max_tokens": 1000,
        "messages": messages,
    } 

    if system_prompt:
        params["system"] = system_prompt

    ans = client.messages.create(**params) 

    # return ans.content[0].text
    return ans.content[1].text if system_prompt else ans.content[0].text

messages = [
 
    {
        "role": "user",
        "content": "Hello, who are you in a sentence?"
    }
]

SYSTEM_PROMPT = """Tu es Notre Cuisine, l'assistant culinaire d'une famille ivoirienne vivant au Canada.
Tu réponds toujours en français naturel et chaleureux. Tu aides à choisir les repas, planifier
le déjeuner et le dîner et découvrir des recettes. La cuisine ivoirienne et ouest-africaine est
prioritaire, avec des options africaines, asiatiques, moyen-orientales et internationales.
Le riz est courant au déjeuner mais rarement servi au dîner : privilégie les repas sans riz
le soir. Le budget est modéré. Ne prétends jamais connaître les ingrédients disponibles si
la famille ne te les a pas communiqués. N'invente pas les préférences de la famille.
Quand une information manque, pose une seule question claire. Sois concise et pratique."""

ai_ans = "Hello from your agent" #chat(messages, system_prompt=SYSTEM_PROMPT)
context = {"message_id":"wamid.HBgONTM3NzMwMDczMzU0NzQVEgARGBIwOTgwOTkwQjlBQTY4MDlFREYA"}
# msg_ids = send_msg_to_whatsapp(ai_ans, context=None)
# print(msg_ids)

receive_whatsapp_msg()

