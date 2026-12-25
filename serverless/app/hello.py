from flask import Flask
app = Flask(__name__)

@app.get("/hello")
def hello():
    return "Hello!", 200, {"Content-Type":"text/plain; charset=utf-8"}
