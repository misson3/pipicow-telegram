# code-tactile-switch-pull-up-internal.py 👈区別のための別名。pi pico上ではcode.pyとする。
# pull-up version with internal resistor
# detect HIGH to LOW change when button is pressed

import board
import digitalio
import time

# pin to read the tactile switch
button_pin = board.GP14

# create a digital input for the button
button = digitalio.DigitalInOut(button_pin)
# set the button as an input
button.direction = digitalio.Direction.INPUT

# --- このようにしてinternal pull-up抵抗を有効にする ---
# enable the internal pull-up resistor
button.pull = digitalio.Pull.UP

while True:
    # read the button state
    # note: button.value is boolean
    button_state = button.value
    # button.value is True when not pressed
    # button.value is False when pressed
    if not button.value:
        print("LOW!!! Button Pressed!")
    else:
        print("HIGH")

    # Small delay to prevent excessive printing in the serial console
    time.sleep(0.2)
