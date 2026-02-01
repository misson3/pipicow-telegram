# code-sweep.py 👈区別のための別名。pi pico上ではcode.pyとする。
# sweep servo back and forth

import time
import board
import pwmio
from adafruit_motor import servo

# create a PWMOut object on pin GP13
# set frequency to 50hz for a servo
# duty_cycle range is 0 (off) to 65535 (fully on)
# 2**1 - 1 = 0 -> 0% duty cycle
# 2**16 -1 = 65535 -> 100% duty cycle
# 2**15 is about half of 65535 -> about 50% duty cycle
# 2**15 here is a place holder, it will be overriden by the servo object.
pwm = pwmio.PWMOut(board.GP13, duty_cycle=2 ** 15, frequency=50)

# Create a servo object, my_servo.
my_servo = servo.Servo(pwm)
# 750, 2250 are defaults
# my_min, my_max = 500, 2500  # from TS90A datasheet
my_min, my_max = 480, 2620  # my tuning
my_servo.set_pulse_width_range(min_pulse=my_min, max_pulse=my_max)

# main loop
while True:
    for angle in range(0, 180, 5):  # 0 - 180 degrees, 5 degrees at a time.
        my_servo.angle = angle
        time.sleep(0.05)
    time.sleep(1)  # 180度まで来たら1秒休む。
    for angle in range(180, 0, -5): # 180 - 0 degrees, 5 degrees at a time.
        my_servo.angle = angle
        time.sleep(0.05)
    time.sleep(5)  # 180度の側とは区別するため、0度まできたら長めに休むようにしておく。
