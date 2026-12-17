# cap | Capstone: secure environmental monitoring
about: Build a system that measures temperature and humidity, sends them securely, stores them, and survives faults. A simulated device counts as complete.
pre: Modules 1 to 10. You can start each milestone as soon as its modules are done.
assess: a repository, a test report, a runbook and a 15-minute presentation.
hw: the physical version uses your board, one temperature and humidity sensor, and a USB cable.
- Join all modules in one system that you can explain line by line
- Say for each claim if it was simulated, measured or not verified

## Milestone 1: brief and architecture | 2 to 3 h | After modules 1 and 6
@make You decide what you build, for whom, and what you will not build.
@lab 1. Choose a real place: a room, a greenhouse, a server cabinet, a store for medicine. Who looks at the data, and what do they decide with it?
2. Fill in the requirements brief from the templates. Minimum: six requirements with number, unit and test, three constraints, three non-goals.
3. Draw two diagrams: the context diagram (system and its surroundings) and the data-flow diagram with trust boundaries.
4. Create your own git repository. Start from a copy of `labs/capstone`.

[[file:labs/capstone/docs/TEMPLATES.md]]
@expect - Every requirement can fail, and you know how to test it
- Every arrow in the diagram has a label: data, protocol, direction
- Trust boundaries are drawn and each has at least one check
- A non-goal says clearly that the system controls nothing dangerous
@fault If you cannot start:
? Too large? Cut it: one device, two measurements, one page for the user.
? Requirements sound like wishes? Ask: "What would I see if this were NOT true?"
@checkpoint | Points | What you see |
|---|---|
| 1 | Lists of features without numbers |
| 2 | Most requirements have a test; diagrams exist |
| 3 | Another person can tell from the documents if the finished system is correct |
@src - [Lesson: Write requirements a test can fail](#m1-2)

## Milestone 2: state model | 2 h | After module 5
@make You describe the complete behaviour before you change any code.
@lab 1. Start with `model/device_fsm.json`. It has startup, connecting, normal work, network loss, fault, update and recovery.
2. Change at least one thing that your place needs. Examples: SLEEPING for battery, or a guard that allows updates only while the battery is full.
3. Write two safety rules and one liveness rule in plain words.
4. Adapt the small model checker from module 5 to your message protocol, with the limited queue.
5. Run the conformance tests, and let them fail before you change the C table.

[[file:labs/capstone/model/device_fsm.json]]
@expect - All states can be reached, and every state except planned end states has a way out
- The decision for each pair (state, event) is written: 100 % of the table
- One trace from your checker, with explanation
- Assumptions and limits of the model are written next to the result
@fault If the model becomes confusing:
? More than nine states? Perhaps two machines are mixed. Separate them.
? The checker does not end? Use smaller numbers, for example 3 readings and 2 queue places.
@checkpoint | Points | What you see |
|---|---|
| 1 | A drawing without rejected events |
| 2 | Complete table, generated tests |
| 3 | A design mistake was found by the model, and you can show the trace |
@src - [Lesson: Let a program find the design bug](#m5-2)

## Milestone 3: device and circuit | 3 to 5 h | After modules 2 to 4
@make You complete the firmware, and draw a circuit whose every voltage is checked.
@lab 1. Build the firmware with your new states. Keep `hal.h` as the only door to the hardware.
2. Draw the wiring for the optional physical version. Example: a BME280 on I2C with an ESP32 board.

| Sensor pin | Board pin | Note |
|---|---|---|
| VCC / VIN | 3.3 V | The chip itself allows 1.71 to 3.6 V. Check what your module allows. |
| GND | GND | Common ground |
| SDA | GPIO21 (example) | Data, needs a pull-up; many modules have one |
| SCL | GPIO22 (example) | Clock, needs a pull-up |

3. Fill in the pin and voltage table, with the datasheet limits and their page numbers.
4. Simulated path: run `build/device`. Wokwi path: use the ESP32 sketch with a DHT22 and type the frames by hand.
5. **Optional, with hardware.** In `labs/capstone/firmware` run `make esp32`, open the sketch, install the sensor library, and flash it. Then `python gateway/gateway.py --device real-01 --serial PORT`. Nothing else in the system changes.

[[file:labs/capstone/firmware/esp32/esp32.ino]]
@expect - `make test` passes without compiler warnings
- A broken sensor leads to FAULT and back, without a restart
- No pin in the table is above its limit, and each limit names its source
- The notebook says "simulated" or "measured" for every value
@fault If the sensor does not answer:
? Power off, then check: 3.3 V, GND, SDA and SCL not swapped.
? Run the I2C scanner from module 4. No address: wiring or power. An address, but wrong values: library or sensor type.
? BME280 or BMP280? They look alike, but the BMP280 has no humidity sensor.
@checkpoint | Points | What you see |
|---|---|
| 1 | It works once on your desk |
| 2 | Errors are handled and tested; limits are documented |
| 3 | The same logic runs on the computer and on a board or in Wokwi, and the differences are explained |
@src - [Bosch BME280 product page and datasheet](https://www.bosch-sensortec.com/products/environmental-sensors/humidity-sensors-bme280/)
- [ESP32 datasheet](https://documentation.espressif.com/esp32_datasheet_en.html)

## Milestone 4: secure message path | 2 to 3 h | After modules 7 and 8
@make You bring readings to the broker, encrypted, with one identity per device.
@lab 1. Write the interface contract: topic, fields, units, time, schema number.
2. Set up broker, TLS and topic rules. Use your own device names.
3. Connect device and gateway. Record the first 20 messages.
4. Repeat the five attacks from module 8 and save the results.
5. Capture the traffic on port 8883 with Wireshark. Search for `temp_c`.
@expect - No password, key or certificate in git
- A device cannot read, and cannot write as another device
- In the capture you see TLS, and no temperature
- A reading that was taken offline arrives with its true time
@fault If the gateway cannot connect:
? Find the first failing layer with the table from module 7.
? `certificate verify failed`: wrong CA file, expired, or a host name that is not in the certificate. This one is made for `localhost`.
@checkpoint | Points | What you see |
|---|---|
| 1 | Messages arrive |
| 2 | Contract, identities and rights are documented and tested |
| 3 | You can explain what TLS does not protect in your design |
@src - [Lesson: One device, one identity](#m8-2)

## Milestone 5: service and dashboard | 3 to 4 h | After module 9
@make You store valid readings, refuse the rest, and show data without lying.
@lab 1. Run the backend. Adapt limits and fields to your contract.
2. Add one function that your user needs: newest value with its age, an alarm limit, minimum and maximum of the day.
3. Make sure the dashboard shows the time of the last reading, and a gap as a gap.
4. Write the data policy: units, time zone, retention, access.
@expect - The same message sent twice is stored once
- Twelve kinds of bad messages are refused with a reason, and the service continues
- Without an API key there is no data
- After 60 s without data, the user can see that the value is old
@fault If data is missing on the screen:
? Look into the table `rejects` first, then into `readings`.
? Data in the table but not in the chart? Compare the time range and the time zone.
@checkpoint | Points | What you see |
|---|---|
| 1 | A list of values |
| 2 | Validation, duplicates and age are handled |
| 3 | A person who does not know the system reads it correctly, including the gaps |
@src - [Lesson: From topic to table to screen](#m9-2)

## Milestone 6: tests and faults | 3 to 4 h | After module 10
@make You prove your requirements and break your system in a controlled way.
@lab 1. Connect every requirement to a test, in a table.
2. Required tests: network loss, malformed data, wrong identity, sensor failure, recovery. Add one that only your system needs.
3. Run the fault plan from module 10, with prediction and reality.
4. Let it run overnight with `SAMPLE_MS=10000`. In the morning compare sequence numbers with the number of rows.
5. Test from a clean copy: `git clone`, install, run all tests.
@expect - All tests pass from the clean copy
- Every requirement has a result, also the ones that fail
- The overnight run has a number for lost readings, not the word "good"
@fault If a test fails only sometimes:
? Do not repeat it until it is green. Save the log, and look at time and order.
? Replace each fixed waiting time by a condition with a limit.
@checkpoint | Points | What you see |
|---|---|
| 1 | Tests for the normal case |
| 2 | Tests from requirements and model, including faults |
| 3 | A surprise was found, explained, repaired, and has its own test |
@src - [Lesson: Break it on purpose](#m10-2)

## Milestone 7: security review and runbook | 2 to 3 h | After modules 8 and 10
@make You look at your system as a critic, then write what the next person needs.
@lab 1. Update the threat model to the system as it is now, not as it was planned.
2. Run the audit checklist from module 8. Save the output.
3. List at least three residual risks with a reason and an owner.
4. Adapt the runbook: start, configuration, monitoring, update, backup, retention, removal of a device.
5. Ask another person to follow it while you stay silent.
@expect - Every high risk has a defence with a test, or a written acceptance
- Another person started the system and restored a backup with the runbook only
- The document says clearly: this is a course project, not a certified or audited system
@fault If you find no risks:
? Take the role of a thief with the device in hand, then of an angry former colleague, then of an electrician who pulls the wrong plug.
? Look at the known limitations in the course runbook: which of them are also true for you?
@checkpoint | Points | What you see |
|---|---|
| 1 | General advice, copied |
| 2 | Risks of this system, with tests and owners |
| 3 | The review changed the design, and you can show what and why |
@src - [NIST IR 8259A](https://csrc.nist.gov/pubs/ir/8259/a/final), a good list to compare with

## Milestone 8: final presentation | 2 to 3 h | At the end
@make You explain the system in 15 minutes, with one live fault and honest limits.
@lab 1. Structure: the problem (2 min), architecture (3), live demo with one fault (4), evidence (3), limits and next steps (3).
2. Fill in the evidence table. Export your [notebook](#notebook) for it.
3. Answer four questions in the talk: What was simulated? What was measured on real hardware? What is still unverified? What would you improve first, and why?
4. Record the demo as a reserve.

Practise with the model of the complete system:

[[w:bench]]
@expect - Every claim on your slides has one of three words: simulated, measured, not verified
- The live fault recovers while the audience watches
- You can open any file and explain it
@fault If you are nervous about questions:
? "I do not know, but this is how I would find out" is a strong answer.
? Prepare three: Why MQTT? What happens if someone steals the device? How do you know that no reading is lost?
@checkpoint | Points | What you see |
|---|---|
| 1 | A tour of the functions |
| 2 | Decisions with reasons, and evidence |
| 3 | The audience knows exactly what they can trust, and what not yet |
@src - [Evidence table in the templates](#cap-1)
