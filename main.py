import time
from controller import Controller

# These seem to be the bounds for the main rectangular light strip area.
SQUARE_END_IDX = 125
MAX_LED_IDX = 254


# --- Main Execution ---
if __name__ == "__main__":
    print("--- USB Backlight HID Control Script ---")
    with Controller() as c:
        print(f"Device found: {c.manufacturer} {c.product}")

        print("Setting all LEDs to a dim white...")
        c.set_section_led([(0, 20, 20, 20, MAX_LED_IDX)])
        time.sleep(1)

        print("\n--- Performing Animation (Press Ctrl+C to stop) ---")

        try:
            trail_length = 10
            while True:
                # --- Knight Rider Animation ---
                # Move a red "scanner" back and forth
                for i in range(1, SQUARE_END_IDX - trail_length):
                    payload = []
                    # Leading bright red LED
                    payload.extend([i, 255, 0, 0, i])
                    # Fading red trail
                    for j in range(trail_length):
                        brightness = 150 - (j * (150 // trail_length))
                        payload.extend([i + j + 1, brightness, 0, 0, i + j + 1])
                    # Add a command to turn off the pixel behind the trail
                    payload.extend(
                        [i + trail_length + 1, 0, 0, 0, i + trail_length + 1]
                    )

                    c.set_sync_screen(payload)
                    time.sleep(0.01)

                # Move scanner back
                for i in range(SQUARE_END_IDX - trail_length, 0, -1):
                    payload = []
                    payload.extend([i, 255, 0, 0, i])
                    for j in range(trail_length):
                        brightness = 150 - (j * (150 // trail_length))
                        payload.extend([i + j + 1, brightness, 0, 0, i + j + 1])
                    payload.extend(
                        [i + trail_length + 1, 0, 0, 0, i + trail_length + 1]
                    )

                    c.set_sync_screen(payload)
                    time.sleep(0.01)

        except KeyboardInterrupt:
            print("\nAnimation stopped by user.")

        # Clear all LEDs using the reliable 'RB' protocol
        print("Clearing all LEDs...")
        c.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])

        print("\n--- Script Finished ---")
