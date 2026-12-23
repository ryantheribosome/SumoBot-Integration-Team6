"""Read the remote Gamepad and send one NEC test frame per button press."""

from machine import I2C, Pin
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from battery_display import BatteryDisplay
from ir_tx.nec import NEC
from seesaw import Seesaw

IR_GPIO = 20
GAMEPAD_LED_GPIO = 3  # LED3. GP1 is the LCD clock.
IR_ADDRESS = 0x01
GAMEPAD_ADDRESS = 0x50
IR_FRAME_INTERVAL_MS = 100
STOP_CODES = (0xA5, 0xA6)
BUTTONS = (
    ("A", 5, 0xA1),
    ("B", 1, 0xA2),
    ("X", 6, 0xA3),
    ("Y", 2, 0xA4),
    ("START", 16, 0xA5),
    ("SELECT", 0, 0xA6),
)
BUTTON_MASK = sum(1 << pin for _, pin, _ in BUTTONS)
JOYSTICK_X = 14
JOYSTICK_Y = 15


def run():
    display = BatteryDisplay.connect()
    gamepad_led = Pin(GAMEPAD_LED_GPIO, Pin.OUT, value=0)
    bus = I2C(0, sda=Pin(16), scl=Pin(17), freq=100_000)
    addresses = bus.scan()
    gamepad_detected = GAMEPAD_ADDRESS in addresses
    gamepad_led.value(gamepad_detected)
    print("I2C devices:", [hex(address) for address in addresses])
    if not gamepad_detected:
        print("Gamepad QT missing at 0x50. Check 3.3 V, GND, SDA and SCL.")
        while True:
            display.refresh_if_due()
            sleep_ms(30)

    gamepad = Seesaw(bus, addr=GAMEPAD_ADDRESS)
    gamepad.pin_mode_bulk(BUTTON_MASK, gamepad.INPUT_PULLUP)
    tx = NEC(Pin(IR_GPIO, Pin.OUT, value=0))
    previous = gamepad.digital_read_bulk(BUTTON_MASK)
    pending = None
    next_tx = ticks_ms()
    last_x = gamepad.analog_read(JOYSTICK_X)
    last_y = gamepad.analog_read(JOYSTICK_Y)
    print("Remote TX ready on GP20. Joystick X={} Y={}".format(last_x, last_y))
    print("Press A, B, X, Y, START or SELECT to send a test frame.")
    while True:
        current = gamepad.digital_read_bulk(BUTTON_MASK)
        # The Gamepad buttons are active-low: a press is a falling edge.
        pressed = previous & ~current
        previous = current
        for name, pin, command in BUTTONS:
            if pressed & (1 << pin):
                if command in STOP_CODES or pending is None or pending[1] not in STOP_CODES:
                    pending = (name, command)

        now = ticks_ms()
        if pending is not None and ticks_diff(now, next_tx) >= 0:
            name, command = pending
            pending = None
            tx.transmit(IR_ADDRESS, command)
            next_tx = ticks_add(now, IR_FRAME_INTERVAL_MS)
            print("TX {}: address=0x{:02X} data=0x{:02X}".format(
                name, IR_ADDRESS, command
            ))

        x = gamepad.analog_read(JOYSTICK_X)
        y = gamepad.analog_read(JOYSTICK_Y)
        if abs(x - last_x) > 50 or abs(y - last_y) > 50:
            print("Joystick X={} Y={}".format(x, y))
            last_x, last_y = x, y
        display.refresh_if_due()
        sleep_ms(10)


if __name__ == "__main__":
    run()
