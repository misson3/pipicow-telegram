# code-memi-gadget.py 👈区別のための別名。pi pico上ではcode.pyとする。
# メッセージ見て！ガジェット
# credentials are stored in a separate file

# place the ssl_cert.py file in the same directory

import board
import digitalio
import os
import pwmio
import socketpool
import ssl
import time
import wifi
from ssl_cert import ssl_cert
import adafruit_requests  # add this to the pi pico lib folder
from adafruit_motor import servo

#
# globals
# my_servo and button variables are accessed in multiple functions
# so I define them in module scope (global scope)
#
# create a PWMOut object on pin GP13
pwm = pwmio.PWMOut(board.GP13, duty_cycle=2**15, frequency=50)
my_servo = servo.Servo(pwm)
# 750, 2250 are defaults
# my_min, my_max = 500, 2500  # from TS90A datasheet
my_min, my_max = 480, 2620  # my tuning
my_servo.set_pulse_width_range(min_pulse=my_min, max_pulse=my_max)

# create pin to read the tactile switch
button_pin = board.GP14
button = digitalio.DigitalInOut(button_pin)
button.direction = digitalio.Direction.INPUT
# button.pull = digitalio.Pull.UP

REST_ANGLE = 90
UP_ANGLE = 180
UP_PAUSE_SECONDS = 3
REST_PAUSE_SECONDS = 1
BUTTON_POLL_SECONDS = 0.05
MAX_ACTIVE_SECOND = 30  # 30はテスト用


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
    print(f"IP Address: {wifi.radio.ipv4_address}", end="")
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
        # print("Type of messages:", type(messages))
        # print(f"Response: {messages}\n")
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
    payload = {"chat_id": chat_id, "text": text}
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        print("Message sent successfully!")
        # adding this part removes duplicate message executed
        # in run_servo_until_button() function
        # I do not know why this removes the duplicate like a magic.
        try:
            data = response.json()
            message_id = data.get("result", {}).get("message_id")
            print(f"Telegram message_id: {message_id}")
        except Exception as e:
            print(f"Failed to parse response JSON: {e}")
        # --------------------------------------------- magic end
    else:
        print(f"Failed to send message: {response.status_code}")


def is_button_pressed():
    """
    Return True when button is pressed.
    Button wiring is pulled-up, so pressed = ground = False.
    """
    return not button.value


def wait_with_button_check(seconds):
    """
    Wait for the given seconds, but exit early if button is pressed.
    Returns True if button was pressed during wait.
    """
    start_time = time.monotonic()
    while (time.monotonic() - start_time) < seconds:
        if is_button_pressed():
            return True
        time.sleep(BUTTON_POLL_SECONDS)
    return False


def run_servo_until_button(requests, telegrambot, chat_id):
    """
    Move servo between 90° and 180° until button is pressed.
    When pressed, return servo to rest and send a confirmation message.
    """
    my_servo.angle = REST_ANGLE
    start_time = time.monotonic()

    while True:
        if (time.monotonic() - start_time) >= MAX_ACTIVE_SECOND:
            my_servo.angle = REST_ANGLE
            msg = "タイムアウトです。誰も反応してくれませんでした。"
            msg += "サーボモーターの動作を止めました。"
            send_message(
                requests,
                telegrambot,
                chat_id,
                msg,
            )
            return
        my_servo.angle = UP_ANGLE
        if wait_with_button_check(UP_PAUSE_SECONDS):
            break
        my_servo.angle = REST_ANGLE
        if wait_with_button_check(REST_PAUSE_SECONDS):
            break

    my_servo.angle = REST_ANGLE
    msg = "誰かがボタンを押ししました。確認完了。"
    send_message(
        requests, telegrambot, chat_id, msg
    )


def handle_command(requests, telegrambot, chat_id, command):
    """
    Handle received command and send appropriate response
    """
    return_message = ""
    if command == "/めみ":
        msg = "めみ起動！確認ボタンが押されるまでサーボが動作します。その間"
        msg += "メッセージを送っても反応しません。"
        msg += f"（最大動作時間は{MAX_ACTIVE_SECOND}秒です）"
        send_message(requests, telegrambot, chat_id, msg)
        run_servo_until_button(requests, telegrambot, chat_id)
        return
    if command == "/うみ":
        return_message = "やま！"
    else:
        return_message = f"I do not understand '{command}'"
    send_message(requests, telegrambot, chat_id, return_message)


def main():
    # I want to make sure that the servo is at rest angle at start
    my_servo.angle = REST_ANGLE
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
