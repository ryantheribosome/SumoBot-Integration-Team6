# SumoBot | ECEN 2440, Team 6

Two Raspberry Pi Picos divide the work. One reads a handheld gamepad and sends infrared commands. The other translates those commands into signals for two drive motors.

This is Ryan Djaber's portfolio fork of [Team 6's integration repository](https://github.com/BenSuda14/SumoBot-Integration-Team6). I worked on the wedge mechanism, including its Onshape model, drawings and raise/lower testing.

## Follow a command

1. The [remote](firmware/Remote_TX/main.py) reads the gamepad over I2C on GP16 and GP17.
2. A button press sends a NEC infrared frame on GP20. A drives forward, B reverses, X turns left and Y turns right.
3. The [robot](firmware/Robot_RX/main.py) decodes the frame and controls motor direction and PWM using the [motor pin mapping](firmware/Robot_RX/motor_test.py).

## Reproduce the milestone

The [firmware directory](firmware/) is an exact extraction of the team's December Milestone 2 ZIP, including the [IR library license](firmware/IR-LICENSE.txt). The loose scripts at the repository root are earlier integration tests.

Use MicroPython on both boards. Follow the [board setup notes](firmware/README.md) and copy each board's folder contents to that Pico, retaining the library directories. Check the wiring against the pin map before applying power. Support the chassis with wheels clear for the first motor test.

## What changed after bench testing

The wedge servo passed its bench test. The archived drive firmware maps A to forward, so the earlier plan to use A for the wedge does not describe this build. The archive contains no separate final servo program.

During competition the low skirt could lift the drive wheels off the surface. That cost traction even when the motors responded correctly. Impacts also exposed a battery retention problem. For a second build, I would check clearance through the full range of wedge travel and test the battery restraint under impact before tuning motor speed.

Based on Team 6's Lab 15 integration notes, Milestone 2 firmware and final project report. The original reports remain in the course workspace.
