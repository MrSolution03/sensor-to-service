# Optional hardware, bought in stages
Nothing here is needed to finish the course. Buy a stage only when you reach its module and you want to see how reality differs from the simulation. No brand is required and no price is given, because both depend on where you live.

**Before you buy anything:** open the current datasheet of the exact part. Check voltage, pins and library support yourself. Product pages and pictures are often wrong.

## Stage 1: with module 2
| Item | What it makes possible | Check this | Cheaper or other way |
|---|---|---|---|
| Breadboard, about 400 or 830 points | Circuits without soldering | Firm contacts, rails marked + and − | Two small ones can be joined |
| Jumper wires (male-male, male-female) | Connections | Flexible, different colours | Solid wire 0.6 mm, cut to length |
| LEDs and resistors (220 Ω, 330 Ω, 1 kΩ, 10 kΩ) | First circuits, pull-ups, dividers | Resistors 0.25 W, values printed on the bag | An assorted set |
| Push buttons, potentiometer 10 kΩ | Input, ADC | Legs that fit the breadboard | From old devices, after testing |
| Basic multimeter | Every real measurement in this course | DC voltage, resistance, continuity sound, mA range, **intact cables and a fuse** | Borrow one |

## Stage 2: with module 4
| Item | What it makes possible | Check this | Cheaper or other way |
|---|---|---|---|
| Microcontroller development board | Real firmware | USB for programming, 3.3 V logic clearly documented, a pin diagram, supported by Wokwi and by a toolchain you can install, Wi-Fi if you want the later extension | Examples: an ESP32 board, a Raspberry Pi Pico W, an STM32 Nucleo (has a debugger, no Wi-Fi) |
| USB cable | Power and data | A **data** cable: some cables only charge. Right plug for the board | Test a cable from your phone with file transfer |
| Digital sensor for temperature and humidity | The capstone | Works at 3.3 V, I2C, datasheet available, module with pull-ups | BME280 (also pressure), SHT3x and SHT4x types, or the slower DHT22 |

Buying two boards is useful: one to compare with, or as a test partner.

## Stage 3: with module 4 and the capstone
| Item | What it makes possible | Check this | Cheaper or other way |
|---|---|---|---|
| Second, analog sensor (light or temperature) | ADC, noise, calibration | Output voltage stays below your ADC limit | A light-dependent resistor and 10 kΩ |
| Logic-level MOSFET, diode, small 5 V motor or fan | Driving loads | MOSFET specified at 2.5 V or 3.3 V gate voltage; diode current above motor current | Keep this one in the simulator |
| 5 V supply or USB charger from a known maker | Loads that USB of the computer should not feed | Short-circuit protection, approval marks of your country | A good USB power bank |

## Only with a clear need
| Item | Buy it when you can say this sentence |
|---|---|
| Logic analyzer, 8 channels, 24 MHz | "I must see what happens on my I2C or SPI wires." |
| Oscilloscope | "I must see the shape of a voltage: noise, ringing, a short drop." |
| Bench supply with current limit | "I build my own circuits and want a safe limit for the current." |

Learn the limits of the instrument first. The ground clip of an oscilloscope is often connected to protective earth, and in the wrong place it makes a short circuit.

## Safety rules for your table
1. Low voltage only: USB or batteries. **Never connect a course circuit to mains voltage**, also not with a relay module.
2. Build and change circuits with the power off. Check twice, then connect.
3. Something is hot or smells? Cut the power first, and think afterwards.
4. Lithium batteries: only with a protection circuit and the right charger. Never short-circuit, pierce or leave them charging alone.
5. Never use a homemade device for safety: no fire alarm, no medical use, no control of machines.
6. A working simulation is no safety check.
