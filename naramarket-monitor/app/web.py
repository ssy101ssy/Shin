from flask import Flask, render_template, request

from . import config, db

app = Flask(__name__)


@app.route("/")
def index():
    keyword = request.args.get("keyword") or None
    bids = db.list_bids(keyword=keyword)
    return render_template(
        "dashboard.html",
        bids=bids,
        keywords=config.KEYWORDS,
        active_keyword=keyword,
        total=db.count_bids(),
    )


def create_app():
    db.init_db()
    return app
