# ECEN 2440 stock SumoBot PCB tests

Open the workspace for browsing both projects. If the Pico extension asks for a single project root, open the board's folder by itself in VS Code before initializing it. Copy each folder's Python files and its IR library subfolder to that Pico, preserving the directory structure. Both boards use MicroPython. Keep each board's own main.py.

| Pico | Startup test | PCB pins |
| --- | --- | --- |
| Remote TX | Prints the I²C scan, reports joystick movement, and sends one NEC frame per Gamepad button press | SDA GP16, SCL GP17, IR TX GP20 |
| Robot RX | Starts the IR button-drive program at boot | J5 Motor A GP12/GP13, J7 Motor B GP14/GP15 |

## Remote drive

Upload Robot_RX to the robot Pico. On boot it waits for the existing remote on GP18 and ignores other IR addresses. A = forward, B = backward, X = left, Y = right, START or SELECT = stop. IR and RF movements last up to 240 ms at 50% duty. A new direction from either receiver can interrupt the current pulse. Test with the wheels raised first. The code assumes J5 is left, J7 is right, and the motors are mirrored. Update A_FORWARD and B_FORWARD if a wheel runs the wrong way.

## Motor bench test

1. Lift both wheels clear of the table. Power the motor driver from the appropriate lab supply and verify its logic rail and MODE level. The stock board pulls MODE high, so the test uses PHASE/ENABLE.
2. Upload `Robot_RX/motor_console_test.py` and `Robot_RX/motor_test.py` together. Interrupt the drive program and run `motor_console_test.py` on the robot Pico and enter commands at the `Motor test >` prompt.
3. Enter `a` or `b` to pulse one motor for 400 ms at 50% duty. Enter `ar` or `br` to reverse that motor. Enter `q` to quit. The outputs start at idle and return to idle after each pulse.

## IR link test

With the wheels lifted or motors disconnected, quit the motor test and run `Robot_RX/ir_receive_test.py` on the robot Pico with `Robot_RX/ir_rx/` installed. The robot terminal should say it is waiting for NEC frames on GP18.

Start the remote Pico. Its I²C scan should show 0x50. Point the remote IR LED at the robot receiver and press A. Both terminals should show address 0x01 and data 0xA1. B, X, Y, START and SELECT use 0xA2 through 0xA6. Joystick movement reports locally on the TX terminal.

The Seesaw driver comes from Lab 12. The bundled NEC drivers are Peter Hinch's micropython_ir files from the existing course projects.
