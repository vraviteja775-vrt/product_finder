"""Load, validate and clean the product CSV."""
import pandas as pd

REQUIRED = ["product_id", "category", "brand", "model", "price_inr"]
NUMERIC = ["price_inr", "ram_gb", "storage_gb", "screen_inches"]


def load_products(path):
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")
    for col in df.columns:
        if col in NUMERIC:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    df = df.dropna(subset=REQUIRED)
    df = df[df["price_inr"] > 0].drop_duplicates("product_id")
    if df.empty:
        raise ValueError("No valid products found in the CSV.")
    products = []
    for row in df.to_dict("records"):
        item = {k: None if pd.isna(v) else v for k, v in row.items()}
        for col in NUMERIC:
            value = item.get(col)
            if value is not None:
                item[col] = int(value) if float(value).is_integer() else float(value)
        products.append(item)
    return products


def to_text(p):
    """Text that gets embedded. Missing fields are left out."""
    fields = [("", "category"), ("brand", "brand"), ("model", "model"), ("type", "type_or_os"),
              ("processor", "processor"), ("RAM GB", "ram_gb"), ("storage GB", "storage_gb"),
              ("screen inches", "screen_inches"), ("battery", "battery"),
              ("noise cancelling", "anc"), ("best for", "best_for"),
              ("features", "key_features"), ("price segment", "price_segment")]
    return ". ".join(f"{label} {p[key]}".strip() for label, key in fields if p.get(key) is not None)
