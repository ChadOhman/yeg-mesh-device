# Antenna lightning and static protection

The board clamps ESD on every cable that leaves the box ([schematic-revA.md](schematic-revA.md#field-connector-protection)) except the antenna. A clamp diode on the RF line would load the +22 dBm transmit signal, so the antenna is protected outside the board: at the antenna, the enclosure entry and the mast.

## What we are protecting against

| Threat | How likely | Goal |
|---|---|---|
| **Static charge on the radiator** from blowing dry snow and cold, dry wind | Every winter, at every outdoor node. An isolated radiator charges until it arcs into the radio. | Drain it continuously, so it never builds up |
| **Surges from nearby strikes** induced in the antenna, coax and the other cables | A few times per summer at exposed sites | Send the surge to ground outside the box, and keep every cable entering the box at the same potential |
| **A direct strike** on the antenna or mast | Rare, and only at the highest sites | Not survivable at this price. The goal is that the node fails safely and the strike current reaches ground outside the building, without passing through it or anyone in it |

## The principle: one bonding point

Damage happens when cables entering the box sit at different potentials during a surge. Each node therefore has **one bonding point at its antenna entry**. Everything that enters the box bonds there, and the bonding point connects to the mast and the mast to ground.

The enclosure is polycarbonate, so the **metal N bulkhead** (or the arrester that replaces it) is the natural bonding point.

## Every outdoor node

1. **DC-ground the antenna, to drain static.**
   - **L3** on the radio sheet is a **shunt RF inductor from RF_ANT to GND beside J5**. It is a DC short but, at 915 MHz, a high impedance.
   - A value around 100 nH gives roughly 575 Ω at 915 MHz. That reflects about 4 % of the signal (return loss about 27 dB) and costs about 0.01 dB, which is negligible.
   - Choose a wire-wound RF inductor whose self-resonance is well above 915 MHz. Set the final value with the VNA on the first boards.
   - This drains static. It is **not** a surge path: a real surge will blow a small inductor, which is why the next steps exist.
   - **Check:** an ohmmeter from the N connector's centre pin to its shell reads a short.
2. **Bond the board to the entry point.**
   - **H1** on the IO sheet is a **plated M3 hole on GND**. Place it near J1, J6 and J7 at layout.
   - Wire it with a short, heavy lead to a ring lug under the N bulkhead's nut.
   - The coax pigtail's thin shield must not be the only path to ground.
3. **Bond the entry point to the mast.**
   - Run a short copper conductor from the bulkhead lug to the mast clamp. Keep it as short and straight as the mounting allows.
   - Bond the solar panel frame to the mast as well.
4. **Route the cables together.**
   - Bring the panel, pod and add-on cables into the box close to the antenna entry.
   - Use drip loops, and keep loops between cables small.

## Exposed sites (highest point around, towers, hilltops, backbone repeaters)

Add an **N-type gas-discharge (GDT) arrester** as the antenna entry, in place of the plain bulkhead:
- **Type:** N-female bulkhead, DC–3 GHz, about a 90 V gas tube with a replaceable cartridge, and a ground lug.
- **Cost:** typically about $20–30 USD.
- **Bonding:** its lug becomes the bonding point for steps 2 and 3 above.
- **Insertion loss:** about 0.1 dB.
- **Inspection:** check the gas tube after each storm season.
- **Alternative: a quarter-wave stub arrester.** It shorts the antenna side to ground at DC, so it also drains static, and it has nothing to wear out. It costs about six times as much as a GDT (priced Dec 2026):

  | Part | Band | Price | Notes |
  |---|---|---|---|
  | PolyPhaser **QWP-NFNFB** (N F/F) | 800–2250 MHz | $132.99 USD (1–24), about $172 CAD from a Canadian reseller | Best fit. The N M/F version, QWP-NMNFB, is $143.99 USD |
  | Fairview **FMSP1066** / Pasternack **PE73SP1066** (N M/F) | 800–2250 MHz | $181.99 USD from Pasternack; Fairview unpriced | Same class, dearer |
  | Citel **PRC900-N/FF** | 870–900 MHz | $100 USD | **Does not cover 902–928 MHz. Do not use** |
  | Unbranded "quarter-wave" N F/F (Alibaba) | Varies, often unstated | $4–6 USD, often 100-piece minimum | Unverified band and surge rating; some listings claim 0–6 GHz, which a quarter-wave stub cannot do |

  **Recommendation:** use a GDT at exposed sites, which is a sixth of the price. Keep the PolyPhaser QWP for a few hard-to-reach backbone towers, where a worn-out gas tube would mean a climb. At about $172 CAD it costs more than the whole node. An unbranded stub could be tried on the VNA, which shows its band, and with an ohmmeter (centre pin shorted to the shell). Its surge rating cannot be checked, so do not rely on it at a tower.

## Grounding the mast

- **Code:** grounding falls under the Canadian Electrical Code (CSA C22.1) Section 54. Rule 54-914 sends mast and arrester grounding to Section 10. Have an electrician confirm the conductor size and the connection for each type of site. Size figures quoted online often come from older editions or from the US NEC.
- **On a building:** the mast ground must bond to the building's grounding electrode system. Do not use a separate, unbonded rod.
- **Run:** route the grounding conductor outside, as short and straight as possible, with no sharp bends. Never route it through the building.
- **Freestanding mast away from buildings:** use its own ground rod at the base.

## Which sites get what

| Site | DC-ground + bonding (all nodes) | GDT arrester | Mast ground |
|---|---|---|---|
| Below the roofline, sheltered (most home sites) | ✅ | Optional | ✅ |
| Rooftop mast above the roofline | ✅ | ✅ | ✅ |
| Tower, hilltop or backbone repeater | ✅ | ✅ (or a PolyPhaser QWP stub if the site is hard to reach) | ✅ |
| Indoor companion | Not needed | — | — |

## Checks

- **At build:**
  - Confirm DC continuity from the antenna centre pin to the shell.
  - Run a VNA sweep with the inductor and any arrester fitted (return loss should stay at or below its pre-protection value).
  - Confirm the board GND to bulkhead lug reads under 1 Ω.
- **Yearly, before storm season:** inspect the bond connections and the arrester cartridge, and redo the coax weatherproofing.
- **From telemetry:** a jump in brown-out count or a silent node after a storm points at a surge. An optional AS3935 lightning sensor (PLAN.md) can log nearby strikes.

## Cost

| Item | Applies to | ~CAD |
|---|---|---|
| Shunt RF inductor at J5 | Every node | 0.10 |
| Ring lug, bonding lead, mast clamp bond | Every node | 3–5 (inside "Mounting & misc") |
| GDT N arrester | Exposed sites only | 30–40 |
| PolyPhaser QWP-NFNFB quarter-wave stub, instead of the GDT | Hard-to-reach backbone towers only | about 172 |
| Mast grounding conductor and clamps | Per site, not per node | Depends on the site |

The arrester is a per-site add-on, like the Tier 3/4 kits, and is not counted in the $100 target.

## Still to do

- L3 is on the antenna feed, directly behind J5. H1 is below the radio, about 30 mm from J5, since the jack moved to the top edge on 29 Dec 2026: run its bonding lead straight to the bulkhead, not along the pigtail.
- Pick the inductor value and part with the VNA on the first boards.
- Get an electrician's sign-off on the mast grounding for a typical rooftop site.
