from flask import Flask, request


def create_app():
    app = Flask(__name__)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/orders")
    def create_order():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or type(body.get("quantity")) is not int or body["quantity"] < 1:
            return {"error": "quantity must be a positive integer"}, 400
        return {"quantity": body["quantity"]}, 201

    return app


app = create_app()
