import os
import json
from flask import Flask, request, jsonify, session
from flask_cors import CORS
import requests

app = Flask(__name__)
app.secret_key = 'your_secret_key'
CORS(app)  # Enable CORS for frontend communication

# Load auth data
def load_auth():
    with open('auth.json') as f:
        return json.load(f)

# Load users data
def load_users_data():
    with open('auth.json') as f:
        return json.load(f)

# Load stock prices data
def load_stock_prices():
    with open('stock_prices.json') as f:
        return json.load(f)

# Gemini API key from environment
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Gemini API endpoint (assumed)
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"

# Authentication endpoint
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    auth_data = load_auth()
    
    user = next((u for u in auth_data['users'] if u['username'] == username and u['password'] == password), None)
    if user:
        session['username'] = username
        session['role'] = user['role']
        return jsonify({"message": "Login successful", "role": user['role']})
    else:
        return jsonify({"error": "Invalid credentials"}), 401

# Fetch user data endpoint (secured)
@app.route('/userdata/<username>', methods=['GET'])
def get_user_data(username):
    # if 'username' not in session or session['username'] != username:
        # print(f"Fetching data for {username}")
        # return jsonify({"error": "Unauthorized"}), 403
    data = load_users_data()
    user_data = next((u for u in data['users'] if u['username'] == username), None)
    return jsonify(user_data or {})

# Fetch stock prices endpoint
@app.route('/stockprices', methods=['GET'])
def get_stock_prices():
    # if 'username' not in session:
        # return jsonify({"error": "Unauthorized"}), 403
    data = load_stock_prices()
    return jsonify(data)

# File upload for super users (PDF)
@app.route('/upload_pdf', methods=['POST'])
def upload_pdf():
    # if 'username' not in session or session.get('role') != 'super':
        # return jsonify({"error": "Unauthorized"}), 403

    if 'pdf_file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['pdf_file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file and file.filename.lower().endswith('.pdf'):
        os.makedirs('uploaded_pdfs', exist_ok=True)
        file.save(os.path.join('uploaded_pdfs', file.filename))
        return jsonify({"message": f"File {file.filename} uploaded successfully"})
    return jsonify({"error": "Invalid file format"}), 400

# Logout endpoint
@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})

from flask import Response

@app.route('/ask', methods=['POST'])
def ask():
    # Get username safely from session or default to 'user1'
    username = session.get('username', 'user1')

    # Get user query from request JSON
    user_query = request.json.get('query', '')
    if not user_query:
        return jsonify({"error": "No query provided"}), 400

    # Load user holdings and stock prices (implement these functions)
    users = load_users_data()        # Should return dict from your auth.json or user data
    stock_prices = load_stock_prices()  # Should return dict of stock prices

    # Find user info based on username
    user_info = next((u for u in users.get('users', []) if u['username'] == username), {})

    # Prepare context string combining user info and recent market prices (limit length for prompt)
    context = f"User info: {user_info}\nMarket Prices (recent): {json.dumps(stock_prices, indent=2)[:1000]}"

    # Build Gemini API prompt combining context and user query
    prompt = f"Answer this query based on the following context:\n{context}\n\nUser question: {user_query}"

    # Set Gemini API URL and headers
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": GEMINI_API_KEY
    }

    # Prepare request body for Gemini API
    body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }

    # Call Gemini API
    response = requests.post(GEMINI_API_URL, headers=headers, json=body)

    if response.status_code == 200:
        data = response.json()
        # Extract answer from Gemini response
        answer = ''
        try:
            answer = data['candidates'][0]['content']
        except (KeyError, IndexError):
            answer = "No answer received from Gemini API."

        return jsonify({"answer": answer})
    else:
        return jsonify({"error": "Gemini API call failed", "details": response.text}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
