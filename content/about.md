# About this course
## How it works
Each lab has the same order: make a prediction, build, compare, find a fault, extend. Most of the time you work with your hands. Theory stands directly before the place where you need it, and deeper theory is optional.

The course grows one system. The message protocol, state machine and tests that you meet in modules 4 to 10 are the same files that become your capstone.

Every Python exercise has two versions: try it alone first, and open the solution afterwards. In the "Find the fault" boxes, the last hint is the answer.

## Three words for the truth
- **Simulated:** a model gave this result. It is as good as the model.
- **Measured:** an instrument gave it, on real hardware, under conditions you wrote down.
- **Not verified:** you believe it, but nobody has tested it.

## What has been checked, and what has not
Checked in December 2026 on Linux:

- The C firmware compiles without warnings (gcc, address and undefined-behaviour sanitizers on) and passes its 23 unit checks.
- All 109 automated tests pass, including the complete path: device program, gateway, Mosquitto 2.0.18 with TLS, and backend.
- All 13 Python exercises: the solution passes its check, and the start code does not.
- The TLA+ model gives 34 states without an error, and its version with the bug gives the expected trace.

**Not verified:**

- Nothing has been run on a physical board or with a physical sensor.
- The Arduino and ESP32 sketches were checked for syntax against stand-in headers. They have not been built with the real ESP32 toolchain, nor run in Wokwi.
- The macOS commands were written from documentation, and not run on a Mac.
- Values marked as examples, such as currents of motors and radios, are no data for your part. Use its datasheet.

## Where your work is saved
Always in this browser. If this copy of the site runs on its own server, you also see **Sign in** at the top. With an account, your progress, notes, code and notebook are saved on that server, and you can continue on any device. Without a connection you can go on working: the changes are sent later.

If there is no **Sign in**, the site has no server, and your work exists only in this browser. Then use the Notebook page to make a backup file. There is no tracking in either case.

## Accessibility
All simulators work with the keyboard: Tab moves, arrow keys change sliders, Space presses buttons. If your system asks for reduced motion, the animations stop, and the same information is in text below each picture. Colour is never the only sign. Light and dark mode follow your system.

## Safety and fairness
Low voltage only. Attack only your own lab. Nothing in this course is a certification, a security audit or an electrical approval.

## Change the course
The lessons are plain text files in the folder `content`. After a change, run `python3 tools/build.py`. `README.md` explains the format.
