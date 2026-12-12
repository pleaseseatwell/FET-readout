
# ============================================================
# FET CURRENT MONITOR V2.0
# Raspberry Pi Pico / RP2040
# MicroPython
#
# TIA transimpedance gain = -3300 V/A
# Inverter: negative -> positive
# ADS1115 A0
# ST7735 RGB565 128x160
#
# Sampling: 500 ms
# Average: 10 valid samples
# TFT refresh: every 5 seconds
# ============================================================

from machine import Pin, I2C, SPI
import time
import framebuf

# ============================================================
# 1. CONFIGURATION
# ============================================================

# I2C
I2C_SDA = 0
I2C_SCL = 1
ADS_ADDR = 0x48

# SPI
SPI_SCK = 10
SPI_MOSI = 11

# ST7735
TFT_RST = 12
TFT_DC = 16
TFT_CS = 17

# TIA
TIA_GAIN = 3300.0

# Zero offset (V)
# Initially disabled: set to measured zero-current voltage
ZERO_OFFSET = 0.00000

# ADC
ADC_RANGE = 4.096

# Sampling
SAMPLE_INTERVAL = 500
SAMPLES_PER_WINDOW = 10

# TFT
WIDTH = 128
HEIGHT = 160

# Colors RGB565
BLACK  = 0x0000
WHITE  = 0xFFFF
GREEN  = 0x07E0
CYAN   = 0x07FF
YELLOW = 0xFFE0
RED    = 0xF800
GRAY   = 0x8410

# ============================================================
# 2. I2C / SPI INITIALIZATION
# ============================================================

i2c = I2C(
    0,
    sda=Pin(I2C_SDA),
    scl=Pin(I2C_SCL),
    freq=100000
)

spi = SPI(
    1,
    baudrate=16000000,
    polarity=0,
    phase=0,
    sck=Pin(SPI_SCK),
    mosi=Pin(SPI_MOSI)
)

tft_rst = Pin(TFT_RST, Pin.OUT)
tft_dc = Pin(TFT_DC, Pin.OUT)
tft_cs = Pin(TFT_CS, Pin.OUT)

tft_cs.value(1)

# ============================================================
# 3. ST7735 DRIVER
# ============================================================

class ST7735:

    def __init__(self):

        self.buffer = bytearray(WIDTH * HEIGHT * 2)

        self.fb = framebuf.FrameBuffer(
            self.buffer,
            WIDTH,
            HEIGHT,
            framebuf.RGB565
        )

        self.tx_buffer = bytearray(len(self.buffer))

        self.reset()
        self.init_display()

    def reset(self):

        tft_rst.value(1)
        time.sleep_ms(50)

        tft_rst.value(0)
        time.sleep_ms(50)

        tft_rst.value(1)
        time.sleep_ms(150)

    def command(self, cmd):

        tft_cs.value(0)
        tft_dc.value(0)
        spi.write(bytes([cmd]))
        tft_cs.value(1)

    def data(self, data):

        tft_cs.value(0)
        tft_dc.value(1)
        spi.write(data)
        tft_cs.value(1)

    def init_display(self):

        self.command(0x01)
        time.sleep_ms(150)

        self.command(0x11)
        time.sleep_ms(120)

        self.command(0xB1)
        self.data(bytes([0x01, 0x2C, 0x2D]))

        self.command(0xB2)
        self.data(bytes([0x01, 0x2C, 0x2D]))

        self.command(0xB3)
        self.data(bytes([
            0x01, 0x2C, 0x2D,
            0x01, 0x2C, 0x2D
        ]))

        self.command(0xB4)
        self.data(bytes([0x07]))

        self.command(0xC0)
        self.data(bytes([0xA2, 0x02, 0x84]))

        self.command(0xC1)
        self.data(bytes([0xC5]))

        self.command(0xC2)
        self.data(bytes([0x0A, 0x00]))

        self.command(0xC3)
        self.data(bytes([0x8A, 0x2A]))

        self.command(0xC4)
        self.data(bytes([0x8A, 0xEE]))

        self.command(0xC5)
        self.data(bytes([0x0E]))

        self.command(0x36)
        self.data(bytes([0xC8]))

        self.command(0x3A)
        self.data(bytes([0x05]))

        self.command(0xE0)
        self.data(bytes([
            0x02, 0x1C, 0x07, 0x12,
            0x37, 0x32, 0x29, 0x2D,
            0x29, 0x25, 0x2B, 0x39,
            0x00, 0x01, 0x03, 0x10
        ]))

        self.command(0xE1)
        self.data(bytes([
            0x03, 0x1D, 0x07, 0x06,
            0x2E, 0x2C, 0x29, 0x2D,
            0x2E, 0x2E, 0x37, 0x3F,
            0x00, 0x00, 0x02, 0x10
        ]))

        self.command(0x13)
        self.command(0x29)

        time.sleep_ms(100)

    def show(self):

        self.command(0x2A)
        self.data(bytes([0, 0, 0, WIDTH - 1]))

        self.command(0x2B)
        self.data(bytes([0, 0, 0, HEIGHT - 1]))

        self.command(0x2C)

        for i in range(0, len(self.buffer), 2):
            self.tx_buffer[i] = self.buffer[i + 1]
            self.tx_buffer[i + 1] = self.buffer[i]

        tft_cs.value(0)
        tft_dc.value(1)
        spi.write(self.tx_buffer)
        tft_cs.value(1)

    def clear(self, color=BLACK):
        self.fb.fill(color)

    def text(self, string, x, y, color=WHITE):
        self.fb.text(str(string), x, y, color)

    def line(self, x1, y1, x2, y2, color=WHITE):
        self.fb.line(x1, y1, x2, y2, color)


# ============================================================
# 4. ADS1115 DRIVER
# ============================================================

class ADS1115:

    def __init__(self, i2c, address=0x48):

        self.i2c = i2c
        self.address = address

    def write_reg(self, reg, value):

        self.i2c.writeto_mem(
            self.address,
            reg,
            bytes([
                (value >> 8) & 0xFF,
                value & 0xFF
            ])
        )

    def read_reg(self, reg):

        data = self.i2c.readfrom_mem(
            self.address,
            reg,
            2
        )

        return (data[0] << 8) | data[1]

    def read_voltage(self):

        # A0 single-ended
        # PGA +/-4.096 V
        # Single-shot
        # 250 SPS
        config = 0xC3A3

        self.write_reg(0x01, config)

        # Wait for conversion
        for _ in range(100):

            status = self.read_reg(0x01)

            if status & 0x8000:
                break

            time.sleep_ms(2)

        else:
            raise OSError("ADS1115 timeout")

        # Read conversion
        raw = self.read_reg(0x00)

        # Signed 16-bit
        if raw & 0x8000:
            raw -= 65536

        voltage = raw * ADC_RANGE / 32768.0

        return voltage


# ============================================================
# 5. CURRENT CALCULATION
# ============================================================

def calculate_current(voltage):

    corrected_voltage = voltage - ZERO_OFFSET

    return corrected_voltage / TIA_GAIN


def format_current(current):

    if abs(current) < 1e-6:

        value = current * 1e9
        unit = "nA"

    elif abs(current) < 1e-3:

        value = current * 1e6
        unit = "uA"

    else:

        value = current * 1e3
        unit = "mA"

    return "{:.3f} {}".format(value, unit)


# ============================================================
# 6. TFT DISPLAY
# ============================================================

def draw_screen(
    tft,
    voltage,
    current,
    valid_count,
    error_count,
    status
):

    tft.clear(BLACK)

    tft.text("FET CURRENT", 8, 5, CYAN)
    tft.text("MONITOR V2.0", 8, 17, WHITE)

    tft.line(5, 30, 123, 30, GRAY)

    tft.text("DRAIN CURRENT", 8, 39, YELLOW)

    tft.text(
        format_current(current),
        8, 57, GREEN
    )

    tft.line(5, 77, 123, 77, GRAY)

    tft.text("ADC VOLTAGE", 8, 86, CYAN)

    tft.text(
        "{:.5f} V".format(voltage),
        8, 101, WHITE
    )

    tft.line(5, 120, 123, 120, GRAY)

    tft.text(
        "SAMPLES: {}".format(valid_count),
        8, 128, WHITE
    )

    tft.text(
        "ERRORS: {}".format(error_count),
        8, 140, RED
    )

    tft.text(
        "STATUS: " + status,
        8, 151, GREEN if status == "RUNNING" else RED
    )

    tft.show()


def draw_error(tft, message):

    tft.clear(BLACK)

    tft.text("SYSTEM ERROR", 8, 15, RED)
    tft.line(5, 30, 123, 30, GRAY)
    tft.text(str(message)[:18], 5, 50, WHITE)

    tft.show()


# ============================================================
# 7. MAIN
# ============================================================

def main():

    print("--------------------------------")
    print("FET CURRENT MONITOR V2.0")
    print("--------------------------------")

    devices = i2c.scan()

    print("I2C devices:", [
        hex(x) for x in devices
    ])

    if ADS_ADDR not in devices:
        raise OSError("ADS1115 not found")

    adc = ADS1115(i2c, ADS_ADDR)

    tft = ST7735()

    error_count = 0

    print("System initialized.")
    print("Sample interval: 500 ms")
    print("Window: 10 valid samples")
    print("TFT refresh: 5 seconds")

    while True:

        voltage_samples = []

        # Collect 10 valid samples.
        # Failed readings are excluded, not replaced by zero.
        while len(voltage_samples) < SAMPLES_PER_WINDOW:

            try:

                voltage = adc.read_voltage()

                voltage_samples.append(voltage)

                print(
                    "Sample {}/{}: {:.6f} V".format(
                        len(voltage_samples),
                        SAMPLES_PER_WINDOW,
                        voltage
                    )
                )

            except Exception as e:

                error_count += 1

                print("ADC ERROR:", repr(e))

                if error_count >= 5:
                    draw_error(tft, "ADC COMM ERROR")
                    raise

            if len(voltage_samples) < SAMPLES_PER_WINDOW:
                time.sleep_ms(SAMPLE_INTERVAL)

        # Average voltage
        average_voltage = (
            sum(voltage_samples) /
            len(voltage_samples)
        )

        # Calculate average current
        average_current = calculate_current(
            average_voltage
        )

        # Update screen
        draw_screen(
            tft,
            average_voltage,
            average_current,
            len(voltage_samples),
            error_count,
            "RUNNING"
        )

        # Serial output
        print("--------------------------------")
        print("Average voltage: {:.6f} V".format(
            average_voltage
        ))

        print("Average current:", format_current(
            average_current
        ))

        print("Valid samples:", len(voltage_samples))
        print("Communication errors:", error_count)
        print("--------------------------------")


# ============================================================
# 8. START PROGRAM
# ============================================================

try:

    main()

except KeyboardInterrupt:

    print("Monitor stopped.")

except Exception as e:

    print("FATAL ERROR:", repr(e))
