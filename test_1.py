
from machine import Pin, I2C
import time

i2c = I2C(
    0,
    sda=Pin(0),
    scl=Pin(1),
    freq=100000
)

ADDR = 0x48

def read_adc():

    config = 0xC3A3

    i2c.writeto_mem(
        ADDR, 0x01,
        bytes([config >> 8, config & 0xFF])
    )

    # Wait for conversion
    for _ in range(100):

        data = i2c.readfrom_mem(
            ADDR, 0x01, 2
        )

        status = (data[0] << 8) | data[1]

        if status & 0x8000:
            break

        time.sleep_ms(2)

    else:
        raise OSError("ADC timeout")

    # Read conversion register
    data = i2c.readfrom_mem(
        ADDR, 0x00, 2
    )

    raw = (data[0] << 8) | data[1]

    # Signed 16-bit conversion
    if raw & 0x8000:
        raw -= 65536

    voltage = raw * 4.096 / 32768.0

    return raw, voltage

while True:

    try:

        raw, voltage = read_adc()

        print(
            "RAW:", raw,
            "| Voltage:", "{:.5f} V".format(voltage)
        )

    except Exception as e:

        print("ERROR:", repr(e))

    time.sleep(0.5)
