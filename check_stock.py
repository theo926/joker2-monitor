#Theoscripts 2026-2027

import os
import sys
import requests

PRODUCT_JSON_URL = os.environ.get(
    "PRODUCT_JSON_URL",
    "https://361sport.com/products/joker-2-reverse.js",
)
TARGET_VARIANT_ID = os.environ.get("TARGET_VARIANT_ID", "68543921487925").strip()
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
NTFY_SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
BASE_PRODUCT_URL = "https://361sport.com/products/joker-2-reverse"


def send_ntfy(title: str, message: str, click_url: str) -> None:
  if not NTFY_TOPIC:
    raise RuntimeError("NTFY_TOPIC environment variable is not set.")

  headers = {
      "Title": title,
      "Priority": "urgent",
      "Tags": "shoe,rotating_light",
      "Click": click_url,
  }
  resp = requests.post(
      f"{NTFY_SERVER}/{NTFY_TOPIC}",
      data=message.encode("utf-8"),
      headers=headers,
      timeout=15,
  )
  resp.raise_for_status()


def is_eu_41(variant: dict) -> bool:
  title = " ".join(str(variant.get("title", "")).upper().split())
  return (
      "EU 41" in title
      or "EU41" in title
      or title.startswith("41 ")
      or title == "41"
      or "M 8 " in title
      or "M 8/" in title
      or "M8/" in title
      or "M8 " in title
      or title == "M8"
      or title == "8"
  )


def main() -> None:
  headers = {
      "User-Agent": (
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
      ),
      "Accept": "application/json,text/plain,*/*",
  }
  resp = requests.get(PRODUCT_JSON_URL, headers=headers, timeout=15)
  resp.raise_for_status()
  data = resp.json()

  variants = data.get("variants", [])
  target = None

  if TARGET_VARIANT_ID:
    target = next(
        (v for v in variants if str(v.get("id")) == TARGET_VARIANT_ID),
        None,
    )

  if not target:
    target = next((v for v in variants if is_eu_41(v)), None)

  if not target:
    available_titles = [f"{v.get('id')}: {v.get('title')}" for v in variants]
    print("Could not match EU 41. Available variants:")
    for line in available_titles:
      print(" -", line)
    sys.exit(0)

  variant_id = target.get("id")
  variant_title = target.get("title", str(variant_id))
  click_url = f"{BASE_PRODUCT_URL}?variant={variant_id}"

  if target.get("available"):
    msg = f"Joker 2 'Reverse' EU 41 ({variant_title}) is in stock!\n{click_url}"
    send_ntfy(
        title="Joker 2 'Reverse' EU 41 In Stock!",
        message=msg,
        click_url=click_url,
    )
    print(f"Alert sent via ntfy for {variant_title} ({variant_id})")
  else:
    print(f"Out of stock: {variant_title} ({variant_id})")


if __name__ == "__main__":
  main()