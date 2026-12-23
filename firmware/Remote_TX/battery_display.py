"""PCF8574 16x2 display and divided battery voltage on the remote Pico."""

from machine import ADC, Pin, SoftI2C
from time import sleep_ms, sleep_us, ticks_add, ticks_diff, ticks_ms

LCD_SDA_GPIO = 0
LCD_SCL_GPIO = 1
LCD_ADDRESSES = (0x27, 0x3F)
BATTERY_ADC_GPIO = 28
ADC_REFERENCE_V = 3.3
# Battery + -> 20 kΩ -> ADC junction -> 10 kΩ -> GND.
DIVIDER_RATIO = 3.0
REFRESH_MS = 1000
BATTERY_CURVE = (
    (8.00, 100), (7.84, 90), (7.68, 80), (7.52, 70), (7.36, 60),
    (7.20, 50), (7.04, 40), (6.88, 30), (6.72, 20), (6.56, 10),
    (6.40, 0),
)


def battery_percentage(voltage):
    if voltage >= BATTERY_CURVE[0][0]:
        return 100
    for (high, high_pct), (low, low_pct) in zip(BATTERY_CURVE, BATTERY_CURVE[1:]):
        if voltage >= low:
            return low_pct + (voltage - low) / (high - low) * (high_pct - low_pct)
    return 0


class LCD:
    def __init__(self, bus, address):
        self.bus = bus
        self.address = address
        sleep_ms(50)
        self._write4(0x30)
        sleep_ms(5)
        self._write4(0x30)
        sleep_us(150)
        self._write4(0x30)
        sleep_us(150)
        self._write4(0x20)
        sleep_us(150)
        for command in (0x28, 0x0C, 0x06, 0x01):
            self._send(command, 0)
        sleep_ms(2)

    def _write4(self, data):
        # PCF8574 bit 3 is the backlight and bit 2 pulses Enable.
        self.bus.writeto(self.address, bytes((data | 0x0C, data | 0x08)))
        sleep_us(50)

    def _send(self, value, rs):
        self._write4((value & 0xF0) | rs)
        self._write4(((value << 4) & 0xF0) | rs)

    def write_row(self, row, text):
        self._send(0x80 if row == 0 else 0xC0, 0)
        for char in "{:<16}".format(text[:16]):
            self._send(ord(char), 1)


class BatteryDisplay:
    def __init__(self, lcd):
        self.lcd = lcd
        self.adc = ADC(BATTERY_ADC_GPIO)
        self.next_refresh = ticks_ms()
        self.last_rows = (None, None)

    @classmethod
    def connect(cls):
        try:
            # GP0/GP1 and GP16/GP17 both map to hardware I2C0 on the Pico.
            bus = SoftI2C(sda=Pin(LCD_SDA_GPIO), scl=Pin(LCD_SCL_GPIO),
                          freq=100_000, timeout=1500)
            devices = bus.scan()
            for address in LCD_ADDRESSES:
                if address in devices:
                    print("Battery LCD found at", hex(address))
                    return cls(LCD(bus, address))
            print("Battery LCD missing on GP0/GP1:", [hex(a) for a in devices])
        except OSError as error:
            print("Battery LCD disabled:", error)
        return cls(None)

    def refresh_if_due(self):
        now = ticks_ms()
        if ticks_diff(now, self.next_refresh) < 0:
            return
        self.next_refresh = ticks_add(now, REFRESH_MS)
        average = sum(self.adc.read_u16() for _ in range(10)) / 10
        sense_voltage = average * ADC_REFERENCE_V / 65535
        battery_voltage = sense_voltage * DIVIDER_RATIO
        charge = battery_percentage(battery_voltage)
        print("Battery: {:.2f} V | GP28: {:.2f} V | Charge est: {:.0f}%".format(
            battery_voltage, sense_voltage, charge
        ))
        if self.lcd is None:
            return
        rows = ("Battery: {:.2f} V".format(battery_voltage),
                "Charge est: {:3.0f}%".format(charge))
        try:
            for row, text in enumerate(rows):
                if text != self.last_rows[row]:
                    self.lcd.write_row(row, text)
        except OSError as error:
            print("Battery LCD disabled:", error)
            self.lcd = None
            return
        self.last_rows = rows
