#Copyright TheoScripts 2026-2027

import os
import re
import requests

BASE_URL = os.environ.get("BASE_URL", "https://361sport.com").rstrip("/")
PRODUCT_HANDLE = os.environ.get("PRODUCT_HANDLE", "joker-2-reverse")
PRODUCT_JSON_URL = os.environ.get(
    "PRODUCT_JSON_URL",
    f"{BASE_URL}/products/{PRODUCT_HANDLE}.js",
)
TARGET_VARIANT_ID = os.environ.get("TARGET_VARIANT_ID", "44942110425141").strip()
TARGET_SIZE = os.environ.get("TARGET_SIZE", "M 8 / W 9.5")
NTFY_TOPIC = os.environ["NTFY_TOPIC"].strip()
VERIFY_CART = os.environ.get("VERIFY_CART", "true").lower() in {"1", "true", "yes"}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
    ),
    "Accept": "application/json,text/plain,*/*",
}


def normalize_size(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\\/", "/")).strip().lower()


def find_variant(variants: list[dict]) -> dict | None:
    if TARGET_VARIANT_ID:
        for v in variants:
            if str(v.get("id", "")) == TARGET_VARIANT_ID:
                return v
        return None

    target = normalize_size(TARGET_SIZE)
    for v in variants:
        candidates = (
            v.get("title", ""),
            v.get("option1", ""),
            v.get("public_title", ""),
        )
        if any(normalize_size(c) == target for c in candidates):
            return v
    return None


def verify_addable_to_cart(variant_id: int) -> tuple[bool, str]:
    session = requests.Session()
    session.headers.update(HEADERS)

    resp = session.post(
        f"{BASE_URL}/cart/add.js",
        json={"id": variant_id, "quantity": 1},
        timeout=20,
    )

    # Best-effort cleanup so any probe cookie/cart state stays tidy
    try:
        session.post(f"{BASE_URL}/cart/clear.js", timeout=10)
    except requests.RequestException:
        pass

    if resp.status_code == 200:
        return True, "cart/add.js returned 200"

    snippet = resp.text.strip().replace("\n", " ")[:180]
    return False, f"cart/add.js returned {resp.status_code}: {snippet}"


def send_ntfy(title: str, message: str, link: str, tags: str = "shoe") -> None:
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        headers={
            "Title": title,
            "Tags": tags,
            "Click": link,
        },
        data=message.encode("utf-8"),
        timeout=15,
    ).raise_for_status()


def main() -> None:
    resp = requests.get(PRODUCT_JSON_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    variants = data.get("variants", [])
    variant = find_variant(variants)
    if not variant:
        print(
            f"Target variant not found (id={TARGET_VARIANT_ID or 'none'}, "
            f"size={TARGET_SIZE}). Available sizes: "
            f"{[v.get('title') for v in variants]}"
        )
        return

    variant_id = int(variant["id"])
    title = variant.get("title") or TARGET_SIZE
    sku = variant.get("sku") or ""
    available = variant.get("available") is True
    inv_mgmt = variant.get("inventory_management")
    link = f"{BASE_URL}/products/{PRODUCT_HANDLE}?variant={variant_id}"

    print(
        f"Matched {title} (id={variant_id}, sku={sku}, "
        f"available={available}, inventory_management={inv_mgmt})"
    )

    if not available:
        print("JSON reports unavailable; no alert sent.")
        return

    if VERIFY_CART:
        ok, reason = verify_addable_to_cart(variant_id)
        print(f"Cart verification: {reason}")
        if not ok:
            print("Suppressed false-positive alert because cart probe failed.")
            return

    send_ntfy(
        title="Joker 2 Reverse EU 41 In Stock",
        message=f"{title} (id {variant_id}) passed stock check on {BASE_URL}.",
        link=link,
    )
    print(f"Alert sent for {title} ({variant_id}).")


if __name__ == "__main__":
    main()