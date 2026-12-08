import json
import os
import requests
from bs4 import BeautifulSoup

# --- CONFIGURE YOUR TARGET HERE ---
TARGET_URL = "https://www.amazon.com/dp/B08HGTPCTW"
CSS_SELECTOR = ".a-price"  # Fallback selector if whole/fraction spans aren't found
ITEM_NAME = "Funko Pop! Joseph Joestar with Iggy"
# ----------------------------------

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]
STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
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


def extract_price(soup: BeautifulSoup) -> str | None:
    whole_el = soup.select_one(".a-price-whole")
    frac_el = soup.select_one(".a-price-fraction")
    symbol_el = soup.select_one(".a-price-symbol")

    if whole_el:
        whole_text = "".join(whole_el.find_all(string=True, recursive=False)).strip().rstrip(".")
        frac_text = frac_el.get_text(strip=True) if frac_el else "00"
        symbol_text = symbol_el.get_text(strip=True) if symbol_el else ""
        if whole_text:
            return f"{symbol_text} {whole_text}.{frac_text}".strip()

    fallback = soup.select_one(CSS_SELECTOR)
    if fallback:
        return " ".join(fallback.get_text(strip=True).split())

    return None


def main() -> None:
    response = requests.get(TARGET_URL, headers=HEADERS, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    title_el = soup.find("title")
    page_title = title_el.get_text(strip=True) if title_el else "Unknown Title"
    snippet = " ".join(response.text.split())[:500]

    print(f"Status: {response.status_code} | URL: {response.url} | Title: '{page_title}'")
    print(f"HTML snippet: {snippet}")

    current_value = extract_price(soup)
    if not current_value:
        print(f"Price not found using whole/fraction spans or selector '{CSS_SELECTOR}'.")
        return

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
