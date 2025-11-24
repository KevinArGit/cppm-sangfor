from flask import Flask, jsonify, request
import requests
import hashlib
import secrets
import time

app = Flask(__name__)

# This is a simple in-memory store for random strings.
# For a production environment, you would use a more robust solution like Redis.
random_string_store = {}
ONE_HOUR_IN_SECONDS = 3600
SHARED_KEY = "test"
IP_WHITELIST = ['10.1.2.26'] # Example IPs, replace with actual allowed IPs

@app.route('/', methods=['POST'])
def submit_data():
    if request.remote_addr not in IP_WHITELIST:
        return jsonify({"error": "Forbidden: IP not whitelisted"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid JSON or empty body"}), 400

    ip = data.get('ip')
    name = data.get('name')

    if not ip:
        return jsonify({"error": "Missing 'ip' parameter"}), 400
    if not name:
        return jsonify({"error": "Missing 'name' parameter"}), 400

    # Clean up old random strings
    current_time = time.time()
    for random_str, timestamp in list(random_string_store.items()):
        if current_time - timestamp > ONE_HOUR_IN_SECONDS:
            del random_string_store[random_str]

    # Generate a unique random string
    while True:
        random_str = secrets.token_hex(16)
        if random_str not in random_string_store:
            break
    
    random_string_store[random_str] = current_time

    # Calculate MD5
    md5_input = SHARED_KEY + random_str
    md5_hash = hashlib.md5(md5_input.encode()).hexdigest()

    # Forward the request
    forward_url = "http://10.1.99.100:9999/v1/online-users"
    forward_body = {
        "name": name,
        "ip": ip,
        "random": random_str,
        "md5": md5_hash
    }

    try:
        response = requests.post(forward_url, json=forward_body)
        response.raise_for_status()  # Raise an exception for bad status codes
        return jsonify(response.json()), response.status_code
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
