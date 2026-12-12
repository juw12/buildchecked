## First pass: kuping

3 findings, 1 things in order, 2 notes. Nothing was printed, compiled or bought.

### Findings

- docs/parts.csv: 13 of 13 lines have no link to a shop or a datasheet (for example: 1 ESP32-C3 SuperMini; 2 OLED 0.96 inch SSD1306 I2C 128x64, 4 pin).
- docs/parts.csv: 8 of 13 lines carry a price marked as an estimate or not looked up.
- BUILD.md is named in README.md, docs/parts.csv but is not in this repository.

### In order

- 16 of 16 STL files are closed surfaces.

### Notes

- No separate build guide; the README has a build section.
- Firmware found (firmware/earshot/earshot.ino). Nothing is compiled in the first pass.

### Printable files

| file | size (mm) | volume (mL) | closed |
| --- | --- | ---: | --- |
| cad/out/earshot_lid_form3.stl | 36.6 x 72.79 x 50.97 | 6.48 | yes |
| cad/out/earshot_lid_in_place.stl | 36.6 x 86.8 x 8.7 | 6.48 | yes |
| cad/out/earshot_lid_print.stl | 36.6 x 86.8 x 8.7 | 6.48 | yes |
| cad/out/earshot_tub_form3.stl | 36.6 x 78.33 x 60.35 | 12.9 | yes |
| cad/out/earshot_tub_print.stl | 36.6 x 86.8 x 13.6 | 12.9 | yes |
| cad/out/part_battery.stl | 31.0 x 42.0 x 6.5 | 8.46 | yes |
| cad/out/part_charger.stl | 17.0 x 26.0 x 4.5 | 1.99 | yes |
| cad/out/part_esp32_board.stl | 18.0 x 22.52 x 1.0 | 0.41 | yes |
| cad/out/part_led.stl | 10.0 x 9.97 x 1.6 | 0.13 | yes |
| cad/out/part_led_chip.stl | 5.0 x 5.0 x 1.6 | 0.04 | yes |
| cad/out/part_microphone.stl | 14.0 x 13.96 x 2.8 | 0.43 | yes |
| cad/out/part_motor.stl | 10.0 x 9.97 x 2.7 | 0.21 | yes |
| cad/out/part_oled_board.stl | 27.3 x 27.8 x 2.4 | 1.82 | yes |
| cad/out/part_oled_glass.stl | 26.7 x 19.26 x 1.5 | 0.77 | yes |
| cad/out/part_touch_pad.stl | 15.0 x 10.5 x 2.2 | 0.35 | yes |
| cad/out/part_usb_socket.stl | 8.94 x 8.3 x 3.26 | 0.24 | yes |
