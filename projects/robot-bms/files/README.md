# Robot BMS design files

Design files for the Robot BMS portfolio project.

- `hardware/Robot_BMS.sch`, `Robot_BMS.brd`, `Robot_BMS.lbr`: EAGLE-format XML, importable into Autodesk Fusion Electronics. The board file is the generated placement; routing was done in Fusion.
- `hardware/gen_bms.py`: the Python script that generated those three files. It reads a few reference
  EAGLE libraries (not included here) for footprints: `python3 gen_bms.py <ref_libs_dir> <out_dir>`.
- `firmware/robot_bms/`: ATtiny1614 supervisor firmware (Arduino / megaTinyCore).
- `firmware/test/test_bms_math.cpp`: host-side unit tests for `bms_math.h`:
  `g++ -std=c++17 -I../robot_bms test_bms_math.cpp && ./a.out`
