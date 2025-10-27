# udp_to_hid_bridge.py
import socket
import logging
from controller import Controller
import time

# CONFIG
UDP_IP = "0.0.0.0"  # bind local
UDP_PORT = 21324  # WARLS default (change to match Prismatik/Hyperion config)
MAX_LEDS = 255  # adjust to your device's max; your controller uses 0..254 in examples

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")


def parse_wled_packet(data: bytes):
    """
    Parse WLED UDP realtime protocols (based on WLED docs).
    Returns list of (index, r, g, b) tuples.
    Supports:
      - protocol 1 (WARLS): pairs of (index, r,g,b)
      - protocol 2 (DRGB): consecutive RGB values (starting at 0)
      - protocol 4 (DNRGB): start index + consecutive RGB values
    """
    if len(data) < 2:
        return []

    proto = data[0]
    timeout = data[1]  # not used, but defined by protocol
    payload = data[2:]

    leds = []

    if proto == 1:  # WARLS: [index, r,g,b] repeated
        # each LED entry: 4 bytes: idx, r, g, b
        if len(payload) % 4 != 0:
            logging.warning("WARLS payload length not divisible by 4")
        for i in range(0, len(payload), 4):
            try:
                idx = payload[i]
                r = payload[i + 1]
                g = payload[i + 2]
                b = payload[i + 3]
            except IndexError:
                break
            if idx <= MAX_LEDS:
                leds.append((idx, r, g, b))
    elif proto == 2:  # DRGB: every LED in order: r,g,b,r,g,b,...
        if len(payload) % 3 != 0:
            logging.warning("DRGB payload length not divisible by 3")
        for i in range(0, len(payload), 3):
            led_index = i // 3
            if led_index > MAX_LEDS:
                break
            r = payload[i]
            g = payload[i + 1] if i + 1 < len(payload) else 0
            b = payload[i + 2] if i + 2 < len(payload) else 0
            leds.append((led_index, r, g, b))
    elif proto == 4:  # DNRGB: start index (2 bytes) then RGB stream
        if len(payload) < 2:
            return []
        start_hi = payload[0]
        start_lo = payload[1]
        start_idx = (start_hi << 8) | start_lo
        rgb_stream = payload[2:]
        if len(rgb_stream) % 3 != 0:
            logging.warning("DNRGB payload not multiple of 3")
        for i in range(0, len(rgb_stream), 3):
            idx = start_idx + (i // 3)
            if idx > MAX_LEDS:
                break
            r = rgb_stream[i]
            g = rgb_stream[i + 1] if i + 1 < len(rgb_stream) else 0
            b = rgb_stream[i + 2] if i + 2 < len(rgb_stream) else 0
            leds.append((idx, r, g, b))
    else:
        logging.debug(f"Unsupported protocol {proto}")
    return leds


def leds_to_set_sync_payload(leds):
    """
    Convert list of (idx,r,g,b) -> the format your Controller expects:
    flat list of groups: [start, r, g, b, end, ...] where start==end for single leds.
    """
    payload = []
    last_idx = -1
    for idx, r, g, b in leds:
        # clamp/validate
        if idx < 0 or idx > MAX_LEDS:
            continue
        if idx == last_idx + 1:
            continue  # skip non-consecutive indices
        last_idx = idx
        payload.extend([idx, r, g, b, idx+1])
    return payload


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    logging.info(f"Listening for UDP realtime on {UDP_IP}:{UDP_PORT}")

    with Controller() as c:
        logging.info(f"Found HID device: {c.manufacturer} {c.product}")

        # Set all LEDs to black initially
        c.set_section_led([(0, 0, 0, 0, MAX_LEDS)])

        try:
            while True:
                data, addr = sock.recvfrom(65536)
                if not data:
                    continue
                leds = parse_wled_packet(data)
                if not leds:
                    continue
                payload = leds_to_set_sync_payload(leds)
                # print(payload)

                # For big updates we call set_sync_screen once per frame
                # (Controller handles chunking).
                try:
                    c.set_sync_screen(payload)
                except Exception as e:
                    logging.exception("Failed to write to HID device")
                # tiny sleep to avoid overloading device (match your device speed)
                time.sleep(0.005)
        except KeyboardInterrupt:
            logging.info("Bridge stopped by user")
        finally:
            sock.close()


if __name__ == "__main__":
    main()
