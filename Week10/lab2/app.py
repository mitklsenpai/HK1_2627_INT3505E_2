import hmac
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from flask import Flask, g, request
from flask_limiter import Limiter
from flask_talisman import Talisman


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    secret = os.environ["JWT_SECRET"]
    password = os.environ["DEMO_PASSWORD"].encode()
    if len(secret.encode()) < 32 or not password:
        raise ValueError("Set JWT_SECRET (at least 32 bytes) and DEMO_PASSWORD")
    database = os.environ.get("POSTS_DB", str(Path(__file__).with_name("posts.sqlite3")))
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL
        )""")

    Talisman(app, force_https=True, force_https_permanent=True,
             content_security_policy={"default-src": "'none'"})

    @app.before_request
    def authenticate():
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        g.identity = None
        if scheme.lower() == "bearer":
            try:
                claims = jwt.decode(token, secret, algorithms=["HS256"],
                                    options={"require": ["sub", "exp"]})
                if claims["sub"]:
                    g.identity = claims
            except jwt.InvalidTokenError:
                pass

    def client_key():
        if request.endpoint != "login" and g.identity:
            return "user:" + g.identity["sub"]
        return "ip:" + (request.remote_addr or "unknown")

    limiter = Limiter(client_key, app=app, storage_uri="memory://")

    @app.post("/auth/login")
    @limiter.limit("5/minute")
    def login():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {"username", "password"}:
            return {"error": "invalid login payload"}, 400
        username, provided = body["username"], body["password"]
        if not isinstance(username, str) or not isinstance(provided, str):
            return {"error": "invalid login payload"}, 400
        if username not in {"alice", "bob"} or not hmac.compare_digest(provided.encode(), password):
            return {"error": "invalid credentials"}, 401
        token = jwt.encode({"sub": username, "scope": "posts:read posts:write",
                            "exp": datetime.now(timezone.utc) + timedelta(minutes=15)},
                           secret, algorithm="HS256")
        return {"access_token": token, "token_type": "Bearer", "expires_in": 900}, 200, {"Cache-Control": "no-store"}

    def authorize(scope):
        if not g.identity:
            return {"error": "missing or invalid token"}, 401, {"WWW-Authenticate": "Bearer"}
        if scope not in g.identity.get("scope", "").split():
            return {"error": "insufficient scope"}, 403
        return None

    @app.post("/posts")
    @limiter.limit("10/minute")
    def create_post():
        error = authorize("posts:write")
        if error:
            return error
        body = request.get_json(silent=True)
        if not valid_post(body) or set(body) != {"title", "content"}:
            return {"error": "invalid title or content"}, 400
        with closing(sqlite3.connect(database)) as db, db:
            cursor = db.execute("INSERT INTO posts (owner, title, content) VALUES (?, ?, ?)",
                                (g.identity["sub"], body["title"], body["content"]))
            post_id = cursor.lastrowid
        return {"id": post_id, **body}, 201, {"Location": f"/posts/{post_id}"}

    @app.route("/posts/<int:post_id>", methods=["GET", "PATCH", "DELETE"])
    def post(post_id):
        error = authorize("posts:read" if request.method in {"GET", "HEAD"} else "posts:write")
        if error:
            return error
        owner = g.identity["sub"]
        with closing(sqlite3.connect(database)) as db, db:
            if request.method in {"PATCH", "DELETE"}:
                db.execute("BEGIN IMMEDIATE")
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT id, title, content FROM posts WHERE id = ? AND owner = ?",
                             (post_id, owner)).fetchone()
            if row is None:
                return {"error": "post not found"}, 404
            data = dict(row)
            if request.method == "DELETE":
                db.execute("DELETE FROM posts WHERE id = ? AND owner = ?", (post_id, owner))
                return "", 204
            if request.method == "PATCH":
                body = request.get_json(silent=True)
                if not valid_post(body):
                    return {"error": "invalid title or content"}, 400
                data.update(body)
                db.execute("UPDATE posts SET title = ?, content = ? WHERE id = ? AND owner = ?",
                           (data["title"], data["content"], post_id, owner))
            return data

    return app


def valid_post(body):
    limits = {"title": 120, "content": 2000}
    return isinstance(body, dict) and bool(body) and all(
        key in limits and isinstance(value, str) and value.strip() and len(value) <= limits[key]
        for key, value in body.items()
    )
