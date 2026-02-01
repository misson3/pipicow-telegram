# code-bot-test.py 👈区別のための別名。pi pico上ではcode.pyとする。
# telegram bot test code
# credentials are stored in a separate file

# place the ssl_cert.py file in the same directory

import os
import socketpool
import ssl
import time
import wifi
from ssl_cert import ssl_cert
import adafruit_requests  # add this to the pi pico lib folder


def load_credentials():
    """
    Load Wi-Fi and Telegram bot credentials from settings.toml
    environment variables.
    """
    # Wi-Fi
    ssid = os.getenv("WIFI_SSID")
    password = os.getenv("WIFI_PASSWORD")
    # Telegram Bot
    telegrambot = os.getenv("botToken")
    chat_id = os.getenv("chatID")
    return ssid, password, telegrambot, chat_id


def connect_wifi(ssid, password):
    """
    Connect to Wi-Fi access point and create socket pool
    """
    print("Initializing...")
    wifi.radio.connect(ssid, password)
    print("connected to WiFi AP!\n")
    pool = socketpool.SocketPool(wifi.radio)
    print(f"IP Address: {wifi.radio.ipv4_address}", end='')
    print(f" '{ssid}' \n")
    return pool


def create_requests_session(pool):
    """
    Create requests session with SSL context using GoDaddy root certificate
    """
    print("creating ssl context...")
    ssl_context = ssl.create_default_context()
    ssl_context.load_verify_locations(cadata=ssl_cert)
    requests = adafruit_requests.Session(pool, ssl_context)
    print("ssl context created!\n")
    return requests


def check_for_commands(requests, telegrambot, chat_id, offset):
    """
    Check for new messages from Telegram bot using long polling.
    """
    print("Checking for new messages...")
    # Long polling: timeout=30 keeps connection open for up to 30 seconds
    url = f"https://api.telegram.org/bot{telegrambot}/getUpdates?timeout=30&offset={offset}"
    try:
        response = requests.get(url)
        messages = response.json()
        #print("Type of messages:", type(messages))
        #print(f"Response: {messages}\n")
        if messages["ok"] and messages["result"]:
            # Process all updates in this batch
            for result in messages["result"]:
                update_id = result["update_id"]
                message = result.get("message", {})
                text = message.get("text", "")
                chat = message.get("chat", {})
                if str(chat.get("id")) == chat_id:
                    print(f"Received message: {text}")
                    if text.startswith("/"):
                        # Return command and next offset (current update_id + 1)
                        return text, update_id + 1
                # Update offset even if message is not for us
                offset = update_id + 1
            # Return None command but updated offset
            return None, offset
    except Exception as e:
        print(f"Error getting updates: {e}")
    # Return None command and same offset on error
    return None, offset


def send_message(requests, telegrambot, chat_id, text):
    """
    Send a message via Telegram bot
    """
    print(f"Sending message: {text}")
    url = f"https://api.telegram.org/bot{telegrambot}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text
    }
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        print("Message sent successfully!")
    else:
        print(f"Failed to send message: {response.status_code}")


def handle_command(requests, telegrambot, chat_id, command):
    """
    Handle received command and send appropriate response
    """
    return_message = ""
    if command == "/うみ":
        return_message = "やま！"
    else:
        return_message = f"I do not understand '{command}'"
    send_message(requests, telegrambot, chat_id, return_message)


def main():
    # Load wi-fi and telegram bot credentials
    ssid, password, telegrambot, chat_id = load_credentials()
    # Connect to Wi-Fi and create requests session
    pool = connect_wifi(ssid, password)
    requests = create_requests_session(pool)

    # Notify that bot is ready
    send_message(requests, telegrambot, chat_id, "準備完了！")

    # Main loop with long polling
    offset = 0  # Start from the beginning, or use None to get recent updates
    print("Starting bot with long polling (30s timeout)...\n")

    # main loop
    while True:
        command, offset = check_for_commands(requests, telegrambot, chat_id, offset)
        if command:
            handle_command(requests, telegrambot, chat_id, command)
        # No sleep needed - long polling handles timing
        # Only brief delay on errors to avoid hammering the server
        time.sleep(1) if command is None and offset == 0 else None


if __name__ == "__main__":
    main()
