"""Listen for NEC frames and log the received address and data."""

from machine import Pin
from time import sleep_ms

from ir_rx.nec import NEC_8

IR_GPIO = 18
IR_ADDRESS = 0x01
BUTTON_NAMES = {
    0xA1: "A",
    0xA2: "B",
    0xA3: "X",
    0xA4: "Y",
    0xA5: "START",
    0xA6: "SELECT",
}


def received(data, address, control):
    if data < 0:
        return
    name = BUTTON_NAMES.get(data, "unknown") if address == IR_ADDRESS else "other remote"
    print("RX {}: address=0x{:02X} data=0x{:02X}".format(name, address, data))


def run():
    receiver = NEC_8(Pin(IR_GPIO, Pin.IN, Pin.PULL_UP), received)
    print("Robot RX ready on GP18. Waiting for NEC frames.")
    try:
        while True:
            sleep_ms(100)
    finally:
        receiver.close()


if __name__ == "__main__":
    run()
