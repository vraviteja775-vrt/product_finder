"""Rule-based understanding of prices, categories, specs and intent."""
import re

CATEGORIES = {
    "Headphones": r"\b(head ?phones?|ear ?phones?|ear ?buds?|buds|headsets?|tws|airpods)\b",
    "Smartphone": r"\b(smart ?phones?|phones?|mobiles?|iphones?)\b",
    "Laptop": r"\b(laptops?|notebooks?|macbooks?)\b",
}
TAGS = {
    "gaming": r"gam(e|es|ing)", "camera": r"camera|photo\w*", "battery": r"battery|backup",
    "student": r"student|college|study", "coding": r"cod(e|ing)|programm\w*",
    "travel": r"travel\w*|commut\w*", "calls": r"calls?|calling", "office": r"office|work",
    "music": r"music", "video": r"video|editing", "creator": r"creator|design",
    "portable": r"portable|lightweight|light weight", "premium": r"premium|flagship",
    "budget": r"budget|cheap|affordable|value",
}
ABSENT_BRANDS = ["nokia", "oppo", "xiaomi", "redmi", "google", "pixel", "lg", "hp", "iqoo",
                 "huawei", "honor", "infinix", "tecno", "skullcandy", "jabra"]
OTHER_ITEMS = r"\b(tv|television|tablets?|ipad|smart ?watch(es)?|watch(es)?|fridge|refrigerator|washing machine|speakers?|monitors?|printers?|cameras?$)\b"

NUM = r"(?:₹|rs\.? ?|inr ?)?(\d+(?:\.\d+)?) ?(k\b|thousand\b|lakhs?\b|lacs?\b)?(?![\d.]| ?(?:gb|tb|hz|mah|w\b|inch|hours?|h\b|kg|g\b|mm))"


def _money(number, unit):
    unit = unit or ""
    scale = 1000 if unit.startswith(("k", "t")) else 100000 if unit.startswith("l") else 1
    return int(float(number) * scale)


def parse_price(text):
    t = text.replace(",", "")
    m = re.search(rf"(?:between|from) {NUM} (?:and|to|-) {NUM}", t) or re.search(rf"{NUM} ?(?:-|to) ?{NUM}", t)
    if m:
        a, au, b, bu = m.groups()
        low, high = sorted([_money(a, au or bu), _money(b, bu)])
        if high >= 1000:
            return {"min_price": low, "max_price": high}
    found = {}
    rules = [("max_price", r"under|below|within|less than|up ?to|max(?:imum)?|budget(?: is| of)?|not more than"),
             ("min_price", r"above|over|more than|at ?least|min(?:imum)?|starting"),
             ("around", r"around|about|near|approx\w*")]
    for key, words in rules:
        m = re.search(rf"\b(?:{words}) {NUM}", t)
        if m and _money(*m.groups()) >= 500:
            value = _money(*m.groups())
            if key == "around":
                return {"min_price": int(value * 0.8), "max_price": int(value * 1.2)}
            found[key] = value
    if not found:
        m = re.fullmatch(rf" *{NUM}(?: budget)? *", t)
        if m and _money(*m.groups()) >= 500:
            found["max_price"] = _money(*m.groups())
    return found


def parse(message, brands):
    text = message.lower().strip()
    found = parse_price(text)
    # "headphones for iPhone users" describes the owner, not the product wanted
    owner = r"\bfor (?:my |an? )?(iphone|android)(?: users?| phone)?\b"
    core = re.sub(owner, " ", text)

    for category, pattern in CATEGORIES.items():
        if re.search(pattern, core):
            found["category"] = category
            break

    include, exclude = [], []
    aliases = {"iphone": "Apple", "macbook": "Apple", "airpods": "Apple", "galaxy": "Samsung", "moto": "Motorola"}
    names = {b.lower(): b for b in brands}
    names.update({k: v for k, v in aliases.items() if v in brands})
    for word, brand in names.items():
        if re.search(rf"\b(?:no|not|except|without|exclude) {word}s?\b", core):
            exclude.append(brand)
        elif re.search(rf"\b{word}s?\b", core):
            include.append(brand)
    if include:
        found["brands"] = sorted(set(include))
    if exclude:
        found["exclude"] = sorted(set(exclude))
    unknown = [b for b in ABSENT_BRANDS if re.search(rf"\b{b}\b", core)]
    if unknown:
        found["unknown_brands"] = unknown

    for pattern, value in [(r"\bandroid\b", "Android"), (r"\bios\b", "iOS"), (r"\bwindows\b", "Windows"),
                           (r"\bmac ?os\b", "macOS"), (r"\bover[- ]?(the[- ])?ear\b", "Over-ear wireless"),
                           (r"\b(ear ?buds|tws|true wireless)\b", "True wireless earbuds")]:
        if re.search(pattern, core):
            found["type"] = value
    if re.search(r"\b(anc|noise[- ]?cancel\w*)\b", core):
        found["anc"] = True

    ram = re.search(r"(\d+) ?gb (?:of )?ram|ram (?:of )?(\d+) ?gb", core)
    if ram:
        found["ram"] = int(ram.group(1) or ram.group(2))
    for size, unit in re.findall(r"(\d+) ?(gb|tb)(?! (?:of )?ram)", core):
        gb = int(size) * (1024 if unit == "tb" else 1)
        if gb >= 64:
            found["storage"] = gb

    tags = [tag for tag, pattern in TAGS.items() if re.search(rf"\b(?:{pattern})\b", text)]
    if tags:
        found["tags"] = tags
    if re.search(r"\b(cheapest|lowest price)\b", text):
        found["sort"] = "asc"
    elif re.search(r"\b(most expensive|costliest|highest price)\b", text):
        found["sort"] = "desc"
    return found
