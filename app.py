import os
import requests
import threading
from flask import Flask, request, jsonify

app = Flask(__name__)

TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')

TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

def send_message(chat_id, text):
    url = f"{TELEGRAM_API_URL}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    requests.post(url, json=payload)

def get_hermes_response(user_message):
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "https://github.com/myhermessd/telegram-bot",
        "X-Title": "Telegram Bot"
    }
    payload = {
        "model": "nousresearch/hermes-3-llama-3.1-405b:free",
        "messages": [
            {"role": "system", "content": "You are a helpful AI assistant powered by Nous Research Hermes 3."},
            {"role": "user", "content": user_message}
        ]
    }
    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()['choices'][0]['message']['content']
    except Exception as e:
        print(f"Error calling OpenRouter: {e}")
        return "Sorry, I encountered an error while processing your request."

def process_message(chat_id, text):
    # Send a typing action to let the user know the bot is thinking
    requests.post(f"{TELEGRAM_API_URL}/sendChatAction", json={"chat_id": chat_id, "action": "typing"})
    
    bot_reply = get_hermes_response(text)
    send_message(chat_id, bot_reply)

@app.route('/', methods=['GET'])
def index():
    return "Bot is running!"

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    if data and "message" in data:
        chat_id = data["message"]["chat"]["id"]
        text = data["message"].get("text", "")
        
        if text:
            # Run in background to avoid Telegram webhook timeout
            thread = threading.Thread(target=process_message, args=(chat_id, text))
            thread.start()
            
    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
