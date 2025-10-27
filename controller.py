import hid
import time

# --- Device Identification ---
# Vendor and Product ID for the USB backlight device.
VENDOR_ID = 0x1A86
PRODUCT_ID = 0xFE07

# --- Protocol Constants ---
RB_HEADER = [0x52, 0x42]  # 'R', 'B' for standard, reliable commands
SC_HEADER = [0x53, 0x43]  # 'S', 'C' for high-throughput screen sync

ACTION_SET_SECTION_LED = 0x86
ACTION_SET_SYNC_SCREEN = 0x80


class Controller:
    # A rolling counter for command IDs.
    __command_id = 0x01
    device: hid.Device

    def __init__(self):
        try:
            self.device = hid.Device(VENDOR_ID, PRODUCT_ID)
        except hid.HIDException as e:
            print(f"\nError: Could not open HID device.")
            print(
                f"Please ensure the device with VID={hex(VENDOR_ID)} and PID={hex(PRODUCT_ID)} is connected."
            )
            print("On Linux, you may need to set udev rules for user access.")
            raise e

    def __enter__(self):
        return self  # allows: `with Controller() as c:`

    def __exit__(self, exc_type, exc_value, traceback):
        self.device.close()

    def __del__(self):
        # As a fallback safety in case someone forgets to use context manager
        try:
            self.device.close()
        except Exception:
            pass  # device might already be closed or not set up

    def __get_next_command_id(self) -> int:
        """Gets the next command ID and handles rollover from 255 back to 1."""
        current_id = self.__command_id
        self.__command_id = (self.__command_id + 1) & 0xFF
        if self.__command_id == 0:
            self.__command_id = 1
        return current_id

    def __calculate_checksum(self, packet_data) -> int:
        """Calculates the 8-bit checksum for a given packet by summing all bytes."""
        return sum(packet_data) & 0xFF

    def set_section_led(self, led_ranges: list[tuple[int, int, int, int, int]]):
        """
        Sets color for one or more ranges of LEDs using the reliable 'RB' protocol.
        This is best for simple, single commands.
        Payload format: (start_index, r, g, b, end_index)
        """
        payload = [byte for t in led_ranges for byte in t]

        # 'RB' Packet Meta Bytes: Header(2) + Length(1) + ID(1) + Opcode(1) + Checksum(1) = 6 bytes
        packet_length = 6 + len(payload)
        if packet_length > 255:
            raise ValueError("Payload too large for 'RB' protocol; use 'SC' instead.")

        command_id = self.__get_next_command_id()
        packet = (
            RB_HEADER + [packet_length, command_id, ACTION_SET_SECTION_LED] + payload
        )

        checksum = self.__calculate_checksum(packet)
        packet.append(checksum)

        # For 'RB' commands, the packet is small and doesn't need chunking.
        # It still requires the 0x00 Report ID prefix.
        data_to_send = b"\x00" + bytes(packet)

        self.device.write(data_to_send)

    def set_sync_screen(self, led_payload: list[tuple[int, int, int, int, int]]):
        """
        Sets colors for multiple LEDs using the high-throughput 'SC' protocol.
        This function handles the necessary chunking for large payloads.
        The payload should be a flat list of bytes, e.g., [start1, r, g, b, end1, start2, ...].
        """
        # 'SC' Packet Meta Bytes: Header(2) + Length(2) + ID(1) + Opcode(1) + Checksum(1) = 7 bytes
        packet_length = 7 + len(led_payload)
        command_id = self.__get_next_command_id()

        # The length field is 2 bytes, big-endian.
        len_be_bytes = packet_length.to_bytes(2, "big")

        # Assemble the logical packet (without checksum yet).
        packet = (
            SC_HEADER
            + [len_be_bytes[0], len_be_bytes[1], command_id, ACTION_SET_SYNC_SCREEN]
            + led_payload
        )

        # Calculate checksum and append it.
        checksum = self.__calculate_checksum(packet)
        packet.append(checksum)

        # Convert the entire logical packet to bytes.
        data_to_send = bytes(packet)

        # USB HID devices transfer data in fixed-size reports (commonly 64 bytes).
        # We must split our large logical packet into chunks of this size.
        report_size = 64

        for i in range(0, len(data_to_send), report_size):
            chunk = data_to_send[i : i + report_size]

            # Pad the final chunk with zeros if it's smaller than the report size.
            if len(chunk) < report_size:
                chunk += b"\x00" * (report_size - len(chunk))

            # Prepend the Report ID (0x00) to the chunk before sending.
            # This is required by the hidapi library.
            report_to_send = b"\x00" + chunk

            self.device.write(report_to_send)
            # A very small delay can help prevent overwhelming the device's buffer.
            time.sleep(0.005)

    @property
    def manufacturer(self) -> str:
        """Returns the manufacturer string of the connected device."""
        return self.device.manufacturer

    @property
    def product(self) -> str:
        """Returns the product string of the connected device."""
        return self.device.product
