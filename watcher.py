import json
import os
import requests
from bs4 import BeautifulSoup

# --- CONFIGURE YOUR TARGET HERE ---
TARGET_URL = "[https://www.amazon.com/dp/B08HGTPCTW](https://www.amazon.com/dp/B08HGTPCTW)"
CSS_SELECTOR = ".price"  # Right-click the price/status on the page -> Inspect -> Right-click element -> Copy -> Copy selector
ITEM_NAME = "Target Item"
# ----------------------------------

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]
STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


def load_state() -> str:
    if not os.path.exists(STATE_FILE):
        return ""
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f).get("last_value", "")


def save_state(value: str) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_value": value}, f, indent=2, ensure_ascii=False)


def send_discord_alert(old_val: str, new_val: str) -> None:
    payload = {
        "embeds": [
            {
                "title": f"🔔 Change Detected: {ITEM_NAME}",
                "url": TARGET_URL,
                "color": 5763719,
                "fields": [
                    {"name": "Previous", "value": old_val or "None", "inline": True},
                    {"name": "Current", "value": new_val, "inline": True},
                ],
            }
        ]
    }
    res = requests.post(WEBHOOK_URL, json=payload, timeout=15)
    res.raise_for_status()


def main() -> None:
    response = requests.get(TARGET_URL, headers=HEADERS, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    element = soup.select_one(CSS_SELECTOR)

    if not element:
        print(f"Selector '{CSS_SELECTOR}' not found on page.")
        return

    current_value = " ".join(element.get_text(strip=True).split())
    previous_value = load_state()

    print(f"Previous: '{previous_value}' | Current: '{current_value}'")

    if current_value != previous_value:
        send_discord_alert(previous_value, current_value)
        save_state(current_value)
        print("Alert sent and state updated.")
    else:
        print("No change.")


if __name__ == "__main__":
    main()
