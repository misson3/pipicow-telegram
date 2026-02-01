# code-tactile-switch-pull-down.py 👈区別のための別名。pi pico上ではcode.pyとする。
# pull-down version with external resistor
# detect LOW to HIGH change when button is pressed

import board
import digitalio
import time

# pin to read the tactile switch
button_pin = board.GP14

# create a digital input for the button
button = digitalio.DigitalInOut(button_pin)
# set the button as an input
button.direction = digitalio.Direction.INPUT

while True:
    # read the button state
    # note: button.value is boolean
    button_state = button.value
    # button.value is True when not pressed
    # button.value is False when pressed
    if button.value:
        print("HIGH!!! Button Pressed!")
    else:
        print("LOW")

    # Small delay to prevent excessive printing in the serial console
    time.sleep(0.2)
