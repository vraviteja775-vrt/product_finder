"""Conversation logic: merge context, filter, rank and reply."""
import re

from . import nlu

TOP_K = 3
MIN_SIMILARITY = 0.28


def rupees(n):
    """Indian digit grouping: 139999 -> ₹1,39,999."""
    s = str(int(n))
    head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return "₹" + (f"{head},{tail}" if head else tail)


def words(text):
    return " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "


class Chatbot:
    def __init__(self, products, index):
        self.products = products
        self.index = index
        self.brands = sorted({p["brand"] for p in products})

    def named_products(self, message):
        text = words(message)
        hits = []
        for p in self.products:
            names = [p["model"]]
            short = re.sub(r"\(.*?\)", "", p["model"]).strip()
            if " " in short:
                names.append(short)
            found = [words(n) for n in names if words(n) in text]
            if found:
                hits.append((max(found, key=len), p))
        # drop "Buds 4" when it only matched inside "Nord Buds 4 Pro"
        return [p for name, p in hits if not any(name != other and name in other for other, _ in hits)]

    def reply(self, message, state):
        text = message.lower().strip()
        if re.fullmatch(r"(hi|hii+|hello|hey|help|good (morning|evening))[ !.?]*", text):
            return self._say("Hi! I can recommend smartphones, laptops and headphones. "
                             "Try “phone under 20000 with good battery”.")
        if re.search(r"\b(reset|start over|clear|new search)\b", text):
            state.clear()
            return self._say("Cleared. What are you looking for?")

        named = self.named_products(message)
        if named:
            state["last"] = [p["product_id"] for p in named]
            return self._say("Here are the details from the catalogue:", named)

        last = [p for i in state.get("last", []) for p in self.products if p["product_id"] == i]
        positions = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2}
        picks = sorted({i for w, i in positions.items() if re.search(rf"\b{w}\b", text) and i < len(last)})
        if picks:
            return self._say("Here are those details:", [last[i] for i in picks])
        if last and re.search(r"\bcompare\b", text):
            return self._say("Side by side:", last)

        found = nlu.parse(message, self.brands)
        if re.search(nlu.OTHER_ITEMS, text) and "category" not in found:
            return self._say("The catalogue only has smartphones, laptops and headphones.")
        if found.get("unknown_brands"):
            return self._say(f"There are no {', '.join(found['unknown_brands']).title()} products in the catalogue. "
                             f"Available brands: {', '.join(self.brands)}.")

        follow = re.search(r"\b(cheaper|less expensive|costlier|pricier|more expensive|more|other|others|any (brand|price|budget))\b", text)
        scores = self.index.scores(message)
        if not found and not follow and max(scores.values()) < MIN_SIMILARITY:
            return self._say("I didn’t understand that. Tell me a product type, budget or use, "
                             "for example “laptop for coding under 60000”.")

        f = state.get("filters", {})
        # naming a product type starts a new search; anything else refines the current one
        if found.get("category") and (found["category"] != f.get("category") or not follow):
            f = {}
        if "max_price" in found and f.get("min_price", 0) > found["max_price"]:
            f.pop("min_price")
        if "min_price" in found and f.get("max_price", 10**9) < found["min_price"]:
            f.pop("max_price")
        tags = sorted(set(f.get("tags", [])) | set(found.get("tags", [])))
        f.pop("sort", None)
        f.update(found)
        f["tags"] = tags
        if "brands" in found:
            f["exclude"] = [b for b in f.get("exclude", []) if b not in found["brands"]]
        if "any brand" in text:
            f.pop("brands", None)
            f.pop("exclude", None)
        if re.search(r"any (price|budget)", text):
            f.pop("min_price", None)
            f.pop("max_price", None)

        skip = set()
        if last and re.search(r"\b(cheaper|less expensive)\b", text):
            f["max_price"] = min(p["price_inr"] for p in last) - 1
            f.pop("min_price", None)
        elif last and re.search(r"\b(costlier|pricier|more expensive)\b", text) and "sort" not in found:
            f["min_price"] = max(p["price_inr"] for p in last) + 1
            f.pop("max_price", None)
        elif re.search(r"\b(more|other|others)\b", text) and not found:
            skip = set(state.get("seen", []))
        else:
            state["seen"] = []
        state["filters"] = f

        matches = [(i, p) for i, p in enumerate(self.products)
                   if self._matches(p, f) and p["product_id"] not in skip]
        if not matches:
            return self._say(self._no_match(f, bool(skip)))

        def rank(pair):
            i, p = pair
            info = f"{p.get('best_for')} {p.get('key_features')} {p.get('price_segment')}".lower()
            boost = sum(0.15 for tag in f["tags"] if tag in info)
            return scores[i] + boost

        matches.sort(key=rank, reverse=True)
        if f.get("sort"):
            matches.sort(key=lambda m: m[1]["price_inr"], reverse=f["sort"] == "desc")
        top = [p for _, p in matches[:TOP_K]]
        state["last"] = [p["product_id"] for p in top]
        state["seen"] = state.get("seen", []) + state["last"]
        summary = self._describe(f)
        intro = f"{len(matches)} match{'es' if len(matches) != 1 else ''}"
        intro += f" for {summary}." if summary else "."
        intro += f" Showing {len(top)}."
        if not f.get("category"):
            intro += " Name a product type to narrow this down."
        return self._say(intro, top)

    def _matches(self, p, f):
        price = p["price_inr"]
        return ((not f.get("category") or p["category"] == f["category"])
                and price >= f.get("min_price", 0) and price <= f.get("max_price", 10**9)
                and (not f.get("brands") or p["brand"] in f["brands"])
                and p["brand"] not in f.get("exclude", [])
                and (not f.get("type") or p.get("type_or_os") == f["type"])
                and (not f.get("anc") or p.get("anc") == "Yes")
                and (p.get("ram_gb") or 0) >= f.get("ram", 0)
                and (p.get("storage_gb") or 0) >= f.get("storage", 0))

    def _describe(self, f):
        parts = [f["category"].lower()] if f.get("category") else []
        parts += f.get("brands", []) + [f"not {b}" for b in f.get("exclude", [])]
        if f.get("type"):
            parts.append(f["type"])
        if f.get("anc"):
            parts.append("ANC")
        if "min_price" in f:
            parts.append(f"from {rupees(f['min_price'])}")
        if "max_price" in f:
            parts.append(f"up to {rupees(f['max_price'])}")
        if f.get("ram"):
            parts.append(f"{f['ram']} GB+ RAM")
        if f.get("storage"):
            parts.append(f"{f['storage']} GB+ storage")
        return ", ".join(parts + f.get("tags", []))

    def _no_match(self, f, seen_all):
        if seen_all:
            return "That’s every match. Change the budget or brand, or type “reset”."
        msg = f"No products match {self._describe(f)}."
        relaxed = {k: v for k, v in f.items() if k not in ("min_price", "max_price")}
        pool = [p for p in self.products if self._matches(p, relaxed)]
        if pool and ("min_price" in f or "max_price" in f):
            prices = [p["price_inr"] for p in pool]
            msg += f" Without the price limit, matches run from {rupees(min(prices))} to {rupees(max(prices))}."
        return msg + " Try changing a requirement, or type “reset”."

    def _say(self, text, products=()):
        return {"reply": text, "products": list(products)}
