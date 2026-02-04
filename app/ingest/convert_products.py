import json
from typing import List, Dict

INPUT_FILE = "products_raw.json"
OUTPUT_FILE = "products_agent.json"


def safe_str(val):
    return str(val).strip() if val is not None else ""


def build_text(product: Dict, variant: Dict) -> str:
    parts = []

    # Tên + thương hiệu
    parts.append(
        f"{product.get('name')} của {product.get('brand')}"
    )

    # Mô tả ngắn (cắt cho gọn)
    desc = safe_str(product.get("description"))
    if desc:
        parts.append(desc[:300])

    # Thuộc tính variant
    attrs = variant.get("attributes") or {}
    if attrs:
        attr_text = ", ".join(
            f"{k}: {v}" for k, v in attrs.items()
        )
        parts.append(f"Phiên bản: {attr_text}")

    # Giá & ưu đãi
    price = variant.get("price")
    if price:
        parts.append(f"Giá {int(price):,}đ")

    if product.get("isOnSale"):
        sale = product.get("salePercentage")
        if sale:
            parts.append(f"Đang giảm giá {sale}%")

    # Tồn kho
    stock = variant.get("stock")
    if stock is not None:
        parts.append(f"Còn {stock} sản phẩm")

    return ". ".join(parts)


def convert_products(raw_products: List[Dict]) -> List[Dict]:
    documents = []

    for product in raw_products:
        # Chỉ lấy sản phẩm ACTIVE
        if product.get("status") != "ACTIVE":
            continue

        variants = product.get("variants") or []
        if not variants:
            continue

        for variant in variants:
            text = build_text(product, variant)

            doc = {
                "id": f"product_{product['id']}_variant_{variant['id']}",
                "text": text,
                "metadata": {
                    "product_id": product["id"],
                    "variant_id": variant["id"],
                    "name": product.get("name"),
                    "brand": product.get("brand"),
                    "category_id": product.get("categoryId"),
                    "price": variant.get("price"),
                    "stock": variant.get("stock"),
                    "on_sale": bool(product.get("isOnSale")),
                }
            }

            documents.append(doc)

    return documents


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        raw_products = json.load(f)

    docs = convert_products(raw_products)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, indent=2)

    print(f"✅ Converted {len(docs)} documents → {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
