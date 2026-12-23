"""Run one short motor pulse for each command from the Pico terminal."""

from machine import Pin

from motor_test import MOTOR_PINS, pulse

# The stock PCB pulls DRV8835 MODE high through R3.
DRIVER_MODE = "phase-enable"
COMMANDS = {
    "a": ("A", False),
    "ar": ("A", True),
    "b": ("B", False),
    "br": ("B", True),
}


def run():
    for inputs in MOTOR_PINS.values():
        for gpio in inputs:
            Pin(gpio, Pin.OUT, value=0)

    print("Motor bench test ready. Lift both wheels clear of the table.")
    print("a/ar = J5 motor A; b/br = J7 motor B. Suffix r reverses.")
    print("Each command runs one short pulse. q quits.")
    while True:
        command = input("Motor test > ").strip().lower()
        if command == "q":
            return
        if command not in COMMANDS:
            print("Enter a, ar, b, br, or q.")
            continue
        motor, reverse = COMMANDS[command]
        polarity = "reverse" if reverse else "normal"
        print("Pulsing motor", motor, polarity)
        pulse(motor, reverse=reverse, mode=DRIVER_MODE)
        print("Motor outputs idle.")


if __name__ == "__main__":
    run()
