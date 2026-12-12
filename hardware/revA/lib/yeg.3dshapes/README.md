# 3D models

| File | Part | Source |
|---|---|---|
| NiceRF_LORA1262.wrl | G-NiceRF LORA1262-915TCXO (U9, LCSC C5356643) | JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), model `WIRELM-SMD_16P-L16.0-W16.0-P2.00_LORA-CC68-915MHZ-TCXO`. Converted from EasyEDA's OBJ mesh to VRML on 12 Dec 2026, unchanged apart from units (mm to 0.1 in). |
| SMA_BWSMA-KE-Z001.wrl | BAT Wireless BWSMA-KE-Z001 vertical SMA jack (J5, LCSC C496549) | JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), model `SMA-TH_5P-L6.5-W6.5-H9.8_BWSMA-KE-Z001`. Converted the same way on 12 Dec 2026. J5 keeps KiCad's stock `SMA_Amphenol_132134_Vertical` footprint (whose own model KiCad 9 doesn't ship); the board file points it at this model. |
| Kangnex_WJ15EDGRC-3.81-04P.wrl | Ningbo Kangnex WJ15EDGRC-3.81-04P-14-00A pluggable header (J6, LCSC C7245) | JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), model `CONN-TH_4P_L16.1-W9.2-H7.0-P3.81`. Converted the same way on 12 Dec 2026. The footprint places it with an offset of (5.715, -2.975, 0) mm, since EasyEDA centres it on the body rather than on pin 1. Replaces the Phoenix MC 1,5/4-G-3.81 stand-in. |
| Molex_Micro-Fit_43650-0300.wrl | Molex Micro-Fit 3.0 43650-0300 battery pack header (J2, LCSC C503478, not fitted by default) | JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), model `CONN-TH_3P-436500300`. Converted the same way on 12 Dec 2026. J2 keeps KiCad's stock Micro-Fit footprint (whose own model KiCad 9 doesn't ship); the board file points it at this model, turned 180 deg and offset (3, 0, 0) mm, since EasyEDA's footprint is KiCad's turned about pin 2. |
| Aosong_AHT20.wrl | Aosong AHT20 humidity and temperature sensor (U13, LCSC C2757850) | JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), model `SENSOR-SMD_L3.0-W3.0-P1.00`. Converted the same way on 12 Dec 2026. Attached by `tools/gen_footprints.py` with no offset or rotation: its pin-1 dot lands on pad 1. |

The EasyEDA models were drawn by LCSC, not the makers: use them for renders, not to check footprints.
