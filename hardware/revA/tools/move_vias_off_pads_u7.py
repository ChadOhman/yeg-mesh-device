# Hand edits for the three vias under U7 that move_vias_off_pads.py could not place by itself
# (pads 9, 39 and 52), plus one tidy-up at R1. Not a program: move_vias_off_pads.py executes it
# when given --manual, and get_via, set_via, drop, retarget, line and connect are its helpers.
#
# The coordinates fit only the board its first run makes from commit 0850876. After any re-route,
# look at what that run lists as FAILED and write new edits; these will not apply.

# --- U7.39 /MCU/LED: move SWCLK's via and top track east, put the LED via beside its pad
swclk = get_via("SWCLK", 138.559, 114.168)
drop("SWCLK", F, 138.177, 113.786, 138.559, 114.168)
drop("SWCLK", B, 138.559, 114.168, 138.208, 114.519)
retarget("SWCLK", F, 138.177, 113.786, 138.177, 107.350, 138.177, 112.8)
retarget("SWCLK", B, 138.208, 114.519, 138.208, 116.541, 138.208, 115.3)
set_via(swclk, 138.95, 114.55, 0.5)
led = get_via("/MCU/LED", 137.65, 113.75)
set_via(led, 138.26, 113.82, 0.5)
line("/MCU/LED", F, 0.2, (137.75, 113.75), (138.26, 113.82))
line("/MCU/LED", B, 0.15, (137.65, 113.75), (138.26, 113.82))
connect("SWCLK", F, 0.15, 138.177, 112.8, 138.95, 114.55)
connect("SWCLK", B, 0.15, 138.95, 114.55, 138.208, 115.3)

# --- U7.52 LORA_RST: via west of the pad; VANE_PWR's bottom-side diagonal goes around it
drop("VANE_PWR", B, 136.824, 106.370, 135.276, 107.917)
rst = get_via("LORA_RST", 136.75, 107.75)
set_via(rst, 136.14, 107.5, 0.5)
connect("VANE_PWR", B, 0.2, 136.824, 106.370, 135.276, 107.917)
line("LORA_RST", F, 0.2, (136.6, 107.7), (136.14, 107.5))
connect("LORA_RST", B, 0.2, 136.14, 107.5, 136.75, 107.75)

# --- U7.9 VANE_ADC and U7.11 LORA_MISO share the pocket between the pad column and WIND
drop("LORA_MISO", F, 129.250, 112.550, 129.648, 112.550)
drop("LORA_MISO", F, 129.648, 112.550, 129.772, 112.427)
drop("LORA_MISO", F, 129.772, 112.427, 129.922, 112.277)
drop("LORA_MISO", B, 129.914, 112.284, 129.922, 112.277)
drop("LORA_MISO", B, 129.914, 112.284, 131.539, 110.660)
drop("VANE_ADC", B, 129.250, 111.750, 129.220, 111.780)
drop("VANE_ADC", B, 129.220, 111.780, 129.220, 112.657)
drop("VANE_ADC", B, 129.220, 112.657, 129.587, 113.024)
retarget("VANE_ADC", B, 129.587, 113.024, 134.101, 113.024, 131.184, 113.024)
drop("WIND", F, 130.472, 112.027, 130.522, 112.977)
drop("WIND", F, 130.522, 112.977, 129.672, 113.827)
line("WIND", F, 0.15, (130.472, 112.027), (130.56, 113.03), (129.672, 113.827))
miso = get_via("LORA_MISO", 129.922, 112.277)
set_via(miso, 129.96, 112.91, 0.5)
vane = get_via("VANE_ADC", 129.25, 111.75)
set_via(vane, 129.96, 112.24, 0.5)
line("VANE_ADC", F, 0.2, (129.4, 111.8), (129.96, 112.24))
line("LORA_MISO", F, 0.2, (129.4, 112.6), (129.96, 112.91))
line("VANE_ADC", B, 0.2, (129.96, 112.24), (130.40, 112.24), (131.184, 113.024))
connect("LORA_MISO", B, 0.2, 129.96, 112.91, 131.539, 110.660)

# --- R1: give the short VIN_RAW link on the bottom an explicit junction (it ended on a track's side)
drop("VIN_RAW", B, 96.905, 122.668, 96.905, 113.278)
line("VIN_RAW", B, 0.4, (96.905, 122.668), (96.905, 122.234), (96.905, 113.278))
