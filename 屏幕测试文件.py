
from machine import Pin, SPI
import time
import framebuf

# =====================================
# 1. Hardware Configuration
# =====================================

WIDTH = 128
HEIGHT = 160

# SPI1: GP10=SCK, GP11=MOSI
spi = SPI(
    1,
    baudrate=10_000_000,
    polarity=0,
    phase=0,
    sck=Pin(10),
    mosi=Pin(11)
)

# GPIO
rst = Pin(12, Pin.OUT)
dc  = Pin(16, Pin.OUT)
cs  = Pin(17, Pin.OUT)

cs.value(1)

# ST7735 address offsets
XSTART = 0
YSTART = 0


# =====================================
# 2. ST7735 Low-level Functions
# =====================================

def command(cmd, data=None, delay=0):
    cs.value(0)

    dc.value(0)
    spi.write(bytes([cmd]))

    if data is not None:
        dc.value(1)
        spi.write(data)

    cs.value(1)

    if delay:
        time.sleep_ms(delay)


def reset():
    rst.value(1)
    time.sleep_ms(50)

    rst.value(0)
    time.sleep_ms(50)

    rst.value(1)
    time.sleep_ms(150)


# =====================================
# 3. ST7735 Initialization
# =====================================

def init_display():

    reset()

    command(0x01, delay=150)  # Software Reset
    command(0x11, delay=120)  # Sleep Out

    # Frame Rate Control
    command(0xB1, b'\x01\x2C\x2D')
    command(0xB2, b'\x01\x2C\x2D')
    command(0xB3, b'\x01\x2C\x2D\x01\x2C\x2D')

    # Display Inversion Control
    command(0xB4, b'\x07')

    # Power Control
    command(0xC0, b'\xA2\x02\x84')
    command(0xC1, b'\xC5')
    command(0xC2, b'\x0A\x00')
    command(0xC3, b'\x8A\x2A')
    command(0xC4, b'\x8A\xEE')
    command(0xC5, b'\x0E')

    # Memory Access Control
    command(0x36, b'\xC8')

    # RGB565: 16-bit color
    command(0x3A, b'\x05')

    # Column Address
    command(0x2A, bytes([
        0x00, XSTART,
        0x00, XSTART + WIDTH - 1
    ]))

    # Row Address
    command(0x2B, bytes([
        0x00, YSTART,
        0x00, YSTART + HEIGHT - 1
    ]))

    # Gamma Correction
    command(0xE0, bytes([
        0x02, 0x1C, 0x07, 0x12,
        0x37, 0x32, 0x29, 0x2D,
        0x29, 0x25, 0x2B, 0x39,
        0x00, 0x01, 0x03, 0x10
    ]))

    command(0xE1, bytes([
        0x03, 0x1D, 0x07, 0x06,
        0x2E, 0x2C, 0x29, 0x2D,
        0x2E, 0x2E, 0x37, 0x3F,
        0x00, 0x00, 0x02, 0x10
    ]))

    command(0x13, delay=10)   # Normal Display Mode
    command(0x29, delay=100)  # Display ON

    print("ST7735 initialized")


# =====================================
# 4. Framebuffer
# =====================================

buffer = bytearray(WIDTH * HEIGHT * 2)

fb = framebuf.FrameBuffer(
    buffer,
    WIDTH,
    HEIGHT,
    framebuf.RGB565
)


# RGB565 colors
BLACK = 0x0000
WHITE = 0xFFFF
RED   = 0xF800
GREEN = 0x07E0
BLUE  = 0x001F


# =====================================
# 5. Display Functions
# =====================================

def set_window():

    command(0x2A, bytes([
        0x00, XSTART,
        0x00, XSTART + WIDTH - 1
    ]))

    command(0x2B, bytes([
        0x00, YSTART,
        0x00, YSTART + HEIGHT - 1
    ]))

    command(0x2C)


def show():

    set_window()

    # MicroPython framebuffer RGB565 uses
    # little-endian byte order.
    # ST7735 expects high byte first.

    tx = bytearray(len(buffer))

    for i in range(0, len(buffer), 2):
        tx[i] = buffer[i + 1]
        tx[i + 1] = buffer[i]

    cs.value(0)
    dc.value(1)

    spi.write(tx)

    cs.value(1)


# =====================================
# 6. Hello World
# =====================================

def main():

    print("Pico TFT Test Starting...")

    init_display()

    # Blue background
    fb.fill(BLUE)

    # Centered text
    message = "Hello World!"

    text_width = len(message) * 8
    x = (WIDTH - text_width) // 2
    y = (HEIGHT - 8) // 2

    fb.text(message, x, y, WHITE)

    # Display
    show()

    print("Hello World displayed!")
    print("Resolution: 128 x 160")
    print("SPI1: GP10 / GP11")


# =====================================
# 7. Run
# =====================================

main()
