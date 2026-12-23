"""Drive the stock SumoBot in brief pulses from the IR remote or RF key fob."""

from collections import deque
from machine import Pin, PWM
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from ir_rx.nec import NEC_8
from motor_test import DUTY_50_PERCENT, MOTOR_PINS

IR_GPIO = 18
IR_ADDRESS = 0x01
DRIVE_PULSE_MS = 240
REVERSAL_PAUSE_MS = 2
# Assumes J5 is the left motor and J7 the right, with mirrored mounting.
A_FORWARD = 0
B_FORWARD = 1

# The stock DRV8835 carrier uses PHASE/ENABLE.
DIRECTIONS = {
    0xA1: ("forward", A_FORWARD, B_FORWARD),
    0xA2: ("backward", 1 - A_FORWARD, 1 - B_FORWARD),
    0xA3: ("left", 1 - A_FORWARD, B_FORWARD),
    0xA4: ("right", A_FORWARD, 1 - B_FORWARD),
}
STOP_CODES = (0xA5, 0xA6)
# J8 D0-D3 pass through the PCB's level dividers to these Pico inputs.
RF_PINS = (7, 6, 5, 4)
RF_SINGLE_BUTTONS = (1, 2, 4, 8)
RF_COMMANDS = (0xA1, 0xA2, 0xA3, 0xA4)  # D0-D3; change if the fob maps differently.
RF_DEBOUNCE_MS = 25


def read_rf_mask(inputs):
    mask = 0
    for channel, pin in enumerate(inputs):
        if pin.value():
            mask |= 1 << channel
    return mask


def run():
    a_phase, a_enable = (Pin(gpio, Pin.OUT, value=0) for gpio in MOTOR_PINS["A"])
    b_phase, b_enable = (Pin(gpio, Pin.OUT, value=0) for gpio in MOTOR_PINS["B"])
    a_pwm = PWM(a_enable, freq=1_000, duty_u16=0)
    b_pwm = PWM(b_enable, freq=1_000, duty_u16=0)
    received_frames = deque((), 16)
    pending_ir = None
    stop_requested = False
    deadline = None
    receiver = None
    rf_inputs = [Pin(gpio, Pin.IN, Pin.PULL_DOWN) for gpio in RF_PINS]
    rf_sample = rf_stable = read_rf_mask(rf_inputs)
    rf_armed = rf_stable == 0
    rf_changed_at = ticks_ms()

    def stop():
        a_pwm.duty_u16(0)
        b_pwm.duty_u16(0)

    def receive(data, address, control):
        nonlocal pending_ir, stop_requested
        received_frames.append((address, data))
        if address != IR_ADDRESS:
            return
        if data in STOP_CODES:
            stop_requested = True
        elif data in DIRECTIONS:
            pending_ir = data

    try:
        receiver = NEC_8(Pin(IR_GPIO, Pin.IN, Pin.PULL_UP), receive)
        print("Robot ready. IR A/B/X/Y drive; START/SELECT stop.")
        print("RF ready. SW6 powers J8; D0/D1/D2/D3 drive.")
        while True:
            now = ticks_ms()
            stopped = stop_requested
            if stopped:
                stop()
                deadline = None
                pending_ir = None
                stop_requested = False
                print("Stop")
            elif deadline is not None and ticks_diff(now, deadline) >= 0:
                stop()
                deadline = None

            rf_command = None
            rf_mask = read_rf_mask(rf_inputs)
            if rf_mask != rf_sample:
                rf_sample = rf_mask
                rf_changed_at = now
            elif rf_mask != rf_stable and ticks_diff(now, rf_changed_at) >= RF_DEBOUNCE_MS:
                rf_stable = rf_mask
                if rf_stable == 0:
                    rf_armed = True
                elif rf_armed:
                    rf_armed = False
                    if rf_stable in RF_SINGLE_BUTTONS:
                        channel = RF_SINGLE_BUTTONS.index(rf_stable)
                        command = RF_COMMANDS[channel]
                        print("RF RX: D{} GP{} {}".format(
                            channel, RF_PINS[channel], DIRECTIONS[command][0]
                        ))
                        rf_command = command
                    else:
                        print("RF RX: multiple outputs high; ignoring")

            ir_command = pending_ir
            pending_ir = None
            command = ir_command if ir_command is not None else rf_command
            if command is not None and not stopped and not stop_requested:
                name, a_direction, b_direction = DIRECTIONS[command]
                if deadline is not None and (a_phase.value(), b_phase.value()) != (a_direction, b_direction):
                    stop()
                    sleep_ms(REVERSAL_PAUSE_MS)
                if not stop_requested:
                    a_phase.value(a_direction)
                    b_phase.value(b_direction)
                    deadline = ticks_add(ticks_ms(), DRIVE_PULSE_MS)
                    a_pwm.duty_u16(DUTY_50_PERCENT)
                    b_pwm.duty_u16(DUTY_50_PERCENT)
                    print(name)
            if received_frames:
                address, data = received_frames.popleft()
                value = "repeat" if data < 0 else "0x{:02X}".format(data)
                print("IR RX: address=0x{:02X} data={}".format(address, value))
            sleep_ms(5)
    finally:
        stop()
        a_pwm.deinit()
        b_pwm.deinit()
        a_enable.init(Pin.OUT, value=0)
        b_enable.init(Pin.OUT, value=0)
        if receiver is not None:
            receiver.close()


if __name__ == "__main__":
    run()
