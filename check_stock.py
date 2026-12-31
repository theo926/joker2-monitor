#Copyright TheoScripts 2026-2027

import os
import re
import requests

BASE_URL = os.environ.get("BASE_URL", "https://361sport.com").rstrip("/")
PRODUCT_HANDLE = os.environ.get("PRODUCT_HANDLE", "joker-2-reverse")
VARIANT_ID = int(os.environ.get("TARGET_VARIANT_ID", "44942110425141"))
TARGET_SIZE = os.environ.get("TARGET_SIZE", "M 8 / W 9.5")
NTFY_TOPIC = os.environ["NTFY_TOPIC"].strip()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def send_ntfy(title: str, message: str, link: str) -> None:
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        headers={"Title": title, "Tags": "shoe", "Click": link},
        data=message.encode("utf-8"),
        timeout=15,
    ).raise_for_status()


def main() -> None:
    link = f"{BASE_URL}/products/{PRODUCT_HANDLE}?variant={VARIANT_ID}"
    resp = requests.get(link, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    html = resp.text

    # Normalize whitespace and strip tags for text checks
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).lower()

    has_out_of_stock_text = (
        "out of stock" in text
        or "sold out" in text
        or "notify me when available" in text
    )
    has_disabled_variant_json = bool(
        re.search(
            rf'"id"\s*:\s*{VARIANT_ID}\b[^}}]*"available"\s*:\s*false',
            html,
        )
    )
    has_add_to_cart_cta = bool(
        re.search(r">\s*(add to cart|add to bag)\s*<", html, re.I)
    )

    print(
        f"HTML check variant={VARIANT_ID}: "
        f"out_of_stock_text={has_out_of_stock_text}, "
        f"json_available_false={has_disabled_variant_json}, "
        f"add_to_cart_cta={has_add_to_cart_cta}"
    )

    if has_out_of_stock_text or has_disabled_variant_json or not has_add_to_cart_cta:
        print("Blocked false positive: page indicates sold out or missing Add to Cart CTA.")
        return

    send_ntfy(
        title="Joker 2 Reverse EU 41 Likely In Stock",
        message=f"{TARGET_SIZE} ({VARIANT_ID}) passed HTML stock check on {link}",
        link=link,
    )
    print("Alert sent.")


if __name__ == "__main__":
    main()