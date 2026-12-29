"""Flask server: web page and REST API."""
import logging
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory

from chatbot.data import load_products
from chatbot.engine import Chatbot

BASE = Path(__file__).parent
CSV_PATH = BASE / "data" / "products_with_image_urls.csv"


def create_app():
    from chatbot.search import SemanticIndex

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    products = load_products(CSV_PATH)
    for p in products:
        local = p.get("image_file")
        if local and (BASE / local).is_file():
            p["image_url"] = "/" + local
    bot = Chatbot(products, SemanticIndex(products))
    sessions = {}

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/images/<path:name>")
    def images(name):
        return send_from_directory(BASE / "images", name)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", products=len(products))

    @app.get("/api/products")
    def all_products():
        return jsonify(products)

    @app.post("/api/chat")
    def chat():
        body = request.get_json(silent=True)
        message = body.get("message") if isinstance(body, dict) else None
        if not isinstance(message, str) or not message.strip():
            return jsonify(error="Type a message first."), 400
        if len(message) > 500:
            return jsonify(error="Keep your message under 500 characters."), 400
        sid = str(body.get("session_id") or uuid.uuid4())[:64]
        if len(sessions) > 500:
            sessions.clear()
        try:
            result = bot.reply(message, sessions.setdefault(sid, {}))
        except Exception:
            logging.exception("Chat request failed")
            return jsonify(error="Something went wrong on the server. Try again."), 500
        return jsonify(session_id=sid, **result)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
