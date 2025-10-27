#!/usr/bin/env python3
"""
LED Mapping Script for Monitor Backlight
This script helps you identify which LED indices correspond to which positions around your monitor.
"""

import time
from controller import Controller

# Constants from your main.py
SQUARE_END_IDX = 125
MAX_LED_IDX = 254

def light_single_led(controller, led_index, r=255, g=255, b=255, duration=2):
    """Light up a single LED for identification."""
    # Turn off all LEDs first
    controller.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])
    time.sleep(0.1)
    
    # Light up the specific LED
    controller.set_section_led([(led_index, r, g, b, led_index)])
    print(f"LED {led_index} is now lit (R={r}, G={g}, B={b})")
    time.sleep(duration)
    
    # Turn it off
    controller.set_section_led([(led_index, 0, 0, 0, led_index)])

def scan_leds(controller, start_idx=0, end_idx=None, step=5, delay=0.5):
    """Scan through LEDs to help identify positions."""
    if end_idx is None:
        end_idx = MAX_LED_IDX
    
    print(f"Scanning LEDs from {start_idx} to {end_idx} (step={step})")
    print("Press Ctrl+C to stop scanning")
    
    try:
        for i in range(start_idx, end_idx + 1, step):
            # Turn off all LEDs
            controller.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])
            time.sleep(0.05)
            
            # Light up current LED in white
            controller.set_section_led([(i, 255, 255, 255, i)])
            print(f"LED {i} is lit")
            time.sleep(delay)
            
    except KeyboardInterrupt:
        print("\nScanning stopped by user")
    finally:
        controller.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])

def mark_corners(controller):
    """Light up specific LEDs to help identify corners."""
    print("\n=== Corner Identification ===")
    
    # Test positions based on your description
    # You mentioned first LED is ~2/3 right from bottom-left
    test_positions = [
        (0, "First LED (your starting position)", 255, 0, 0),      # Red
        (25, "Quarter way", 0, 255, 0),                           # Green
        (50, "Halfway", 0, 0, 255),                               # Blue
        (75, "Three-quarters", 255, 255, 0),                      # Yellow
        (100, "Near end of first side?", 255, 0, 255),           # Magenta
        (SQUARE_END_IDX, "Square end index", 0, 255, 255),       # Cyan
        (150, "Mid-range", 255, 128, 0),                          # Orange
        (200, "Higher range", 128, 0, 255),                       # Purple
        (MAX_LED_IDX, "Last LED", 255, 255, 255)                 # White
    ]
    
    for idx, description, r, g, b in test_positions:
        input(f"\nPress Enter to light LED {idx} ({description})...")
        light_single_led(controller, idx, r, g, b, duration=3)

def interactive_test(controller):
    """Interactive mode to test specific LEDs."""
    print("\n=== Interactive LED Testing ===")
    print("Enter LED numbers to test (0-254), or 'q' to quit")
    
    while True:
        try:
            user_input = input("\nEnter LED index (or 'q' to quit): ").strip()
            if user_input.lower() == 'q':
                break
                
            led_idx = int(user_input)
            if 0 <= led_idx <= MAX_LED_IDX:
                light_single_led(controller, led_idx, 255, 255, 255, duration=2)
            else:
                print(f"LED index must be between 0 and {MAX_LED_IDX}")
                
        except ValueError:
            print("Please enter a valid number or 'q' to quit")
        except KeyboardInterrupt:
            break
    
    # Clear all LEDs
    controller.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])

def main():
    print("=== LED Position Mapping Tool ===")
    print("This tool helps identify which LEDs are at which positions around your monitor")
    print()
    
    with Controller() as c:
        print(f"Connected to: {c.manufacturer} {c.product}")
        
        # Clear all LEDs
        c.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])
        
        while True:
            print("\nChoose an option:")
            print("1. Test specific corner/key positions")
            print("2. Scan through all LEDs (step by step)")
            print("3. Interactive LED testing")
            print("4. Quick scan (every 5th LED)")
            print("5. Slow scan (every LED, 1 second each)")
            print("q. Quit")
            
            choice = input("\nEnter your choice: ").strip().lower()
            
            if choice == 'q':
                break
            elif choice == '1':
                mark_corners(c)
            elif choice == '2':
                scan_leds(c, 0, MAX_LED_IDX, 1, 0.3)
            elif choice == '3':
                interactive_test(c)
            elif choice == '4':
                scan_leds(c, 0, MAX_LED_IDX, 5, 0.5)
            elif choice == '5':
                scan_leds(c, 0, MAX_LED_IDX, 1, 1.0)
            else:
                print("Invalid choice. Please try again.")
        
        # Final cleanup
        print("\nCleaning up - turning off all LEDs...")
        c.set_section_led([(0, 0, 0, 0, MAX_LED_IDX)])
        print("Done!")

if __name__ == "__main__":
    main()