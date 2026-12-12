from flask import Flask

app = Flask(__name__)

@app.get("/")
def index():
    return {"student": "Igor Berdov", "group": "PADII", "image": "pr13-web-v1", "status": "ok"}
