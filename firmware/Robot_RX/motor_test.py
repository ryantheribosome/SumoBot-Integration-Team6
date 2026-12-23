"""Pulse one unloaded wheel from the Pico terminal after checking MODE."""

from machine import Pin, PWM
from time import sleep_ms

MOTOR_PINS = {"A": (12, 13), "B": (14, 15)}
DUTY_50_PERCENT = 32_768
PULSE_MS = 400


def pulse(motor, reverse=False, *, mode):
    """Run one short pulse; lift the wheels clear and verify driver MODE first."""
    if motor not in MOTOR_PINS:
        raise ValueError("Choose motor A or B")
    if mode not in ("phase-enable", "in-in"):
        raise ValueError("Use phase-enable for MODE high or in-in for MODE low")

    a1, a2 = (Pin(gpio, Pin.OUT, value=0) for gpio in MOTOR_PINS["A"])
    b1, b2 = (Pin(gpio, Pin.OUT, value=0) for gpio in MOTOR_PINS["B"])
    first, second = (a1, a2) if motor == "A" else (b1, b2)
    if mode == "phase-enable":
        first.value(int(reverse))
        drive = second
    else:
        drive = second if reverse else first

    pwm = None
    try:
        pwm = PWM(drive, freq=1_000, duty_u16=0)
        pwm.duty_u16(DUTY_50_PERCENT)
        sleep_ms(PULSE_MS)
    finally:
        if pwm is not None:
            pwm.duty_u16(0)
            pwm.deinit()
        for pin in (a1, a2, b1, b2):
            pin.init(Pin.OUT, value=0)
