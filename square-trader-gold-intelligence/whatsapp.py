import os
import logging
import requests

log = logging.getLogger(__name__)

def send_whatsapp(message):
    token = os.getenv("WHATSAPP_TOKEN", "").strip()
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    recipient = os.getenv("WHATSAPP_TO", "").strip()
    if not (token and phone_id and recipient):
        log.warning("WhatsApp not configured. Message will be printed to logs.")
        print("\n--- WHATSAPP MESSAGE (NOT SENT) ---\n" + message + "\n--- END ---\n")
        return False
    url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp", "to": recipient, "type": "text",
        "text": {"preview_url": True, "body": message[:4000]}
    }
    response = requests.post(url, json=payload, timeout=25,
                             headers={"Authorization": f"Bearer {token}"})
    if response.status_code >= 400:
        log.error("WhatsApp API error %s: %s", response.status_code, response.text[:1000])
        response.raise_for_status()
    log.info("WhatsApp message accepted by API.")
    return True
