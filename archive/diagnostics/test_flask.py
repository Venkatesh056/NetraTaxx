from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/api/status")
def api_status():
    return jsonify({"status": "ok"})

@app.route("/api/test")
def api_test():
    return jsonify({"test": "works"})

if __name__ == "__main__":
    print("Starting test Flask app...")
    app.run(debug=False, host="0.0.0.0", port=5001)
