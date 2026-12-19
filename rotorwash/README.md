# ROTORWASH

An open-world military helicopter sandbox in one self-contained HTML file. Three.js r160 loads from a CDN; there are no build tools and no external assets. Every model, texture and sound is generated in code.

## Run
Open `rotorwash/index.html` in a modern desktop browser. It needs internet access for the Three.js CDN. Some browsers block ES modules on `file://`; if yours does, serve the folder:

```bash
cd rotorwash && python3 -m http.server 8000
```

Then open http://localhost:8000.

URL options: `?seed=N` (world seed) and `?autostart=1` (skip the menu).

## Controls (arcade; sim mapping is in the in-game Controls panel)
| Key | Action |
|---|---|
| W/S | Cyclic forward/back (plane mode: pitch) |
| A/D | Yaw (plane mode: bank and turn) |
| E/Shift, Q/Ctrl | Climb / descend (plane mode: throttle) |
| Mouse / LMB / RMB | Look and aim / fire / missile lock |
| 1–4, wheel | Select weapon |
| L (or F) | Flares |
| H / G | Sling hook / troops board-unload |
| R | Service at base/FARP · on foot: request pickup |
| R / F (tilt-rotor) | Nacelles up / down: HOVER 90° · TRANSITION 45° · PLANE 0° (F wraps from PLANE back to HOVER) |
| X | Throttle cut |
| C / Z / N | Camera / zoom / sensor (thermal, NV) |
| M / J / K / B / T / V | Map / contracts / hangar / FARP shop / squad marker / spot |

## Aircraft
You start in the tilt-rotor with unlimited money (credits refill every frame and show as ∞).

Six airframes:
- Scout, Transport, **SAILFISH Tilt-Rotor** (starting aircraft)
- Gunship (rep 2)
- Heavy-Lift (rep 3)
- Experimental (rep 6)

The tilt-rotor carries 12 troops and slings up to 2400 kg. It has no autorotation, so engine loss means a hard landing in hover or a glide to a beach or ditching at sea in plane mode. It makes rotor wash only with the nacelles above 60°, and its large rotor discs strike trees, buildings and terrain, so it needs a clear landing zone. Plane mode stalls below about 27 m/s.

## Battles, extraction and rescue
- Frontline battles start near you every so often: two armies of tanks, jeeps, trucks and about 16 infantry each fight it out at a contested base. They show as ⚔ on the HUD and map, and Accord wins hurt the enemy garrison.
- Extraction and CSAR: land (or hover low) within about 200 m of the squad or pilot and they board by themselves. Land or hover low at any friendly base to finish.
- Shot down: press R on foot and the rescue helicopter lands next to you and picks you up.

## Weapons, carriers and friendly aircraft

- **Know what you're firing:** the weapon name and ammo sit under the crosshair, and a banner shows the full name when you switch: 7.62mm MINIGUN, 30mm CHAIN GUN, 70mm ROCKET POD, ATGM GUIDED MISSILES. The guns, rocket pods and missile rails are modelled on the aircraft.
- **WEAPON CAM:** press **C** to cycle CHASE → COCKPIT → ORBIT → TARGETING → WEAPON CAM. Weapon cam sits right behind the gun or pod you have selected.
- **Aircraft carriers:** CVN-71 RESOLUTE (home) and CVN-74 TIDEWATER (forward), each with escorts and deck AA guns. Land on the deck to rearm, repair and refuel.
- **Friendly air wing:** HAWK gunships and VIPER jets launch from the carriers, fly cover, and hit enemy forces near battles on their own.
- **Y = airstrike:** a VIPER bombs the point you are aiming at. 40-second cooldown. If the jet is shot down, another jet takes over the strike.

## Flying the VIPER jet

- **U** puts you in the VIPER strike jet on the carrier deck. Press **U** again to go back to your helicopter (if you're in the air, you land on the carrier deck).
- **Throttle:** Shift/E up, Ctrl/Q down. 100% is afterburner.
- **Flying:** W/S pitch, A/D bank to turn. In sim mode A/D roll and Q/E is rudder.
- **Catapult:** on the deck, push the throttle to full and the catapult fires you off the bow.
- **Weapons:** 30mm cannon, ATGMs, a 70mm rocket pod and 500lb bombs. With bombs selected, the HUD shows a BOMB IMPACT circle.
- **Carrier landing:** fly toward the bow at about 75 m/s, throttle around 30% (gear and flaps drop automatically below 300 m), and keep your sink rate under 7 m/s. Touch down on the back half of the deck and the arrestor wire stops you. Miss the wires and it's a bolter: go full throttle and go around. The HUD marks the DECK.
- **Runways:** the jet can also land on flat ground. Set the throttle to 0 for brakes.
- **Helicopters** land on the carrier deck too. Descend slowly and arcade mode flares the last few metres for you. Press R on the deck to rearm and refuel.

## Boost and HUD

- **Hold B for boost.** Rocket boosters on every aircraft give a huge burst of speed. The meter at the bottom of the screen drains while you boost and refills once you let go. All helicopters also have higher top speeds.
- **HUD:** a bank-angle arc, red brackets on enemy aircraft and amber brackets on AA, arrows at the screen edge for threats you can't see, and a target box (locked target or nearest threat) showing distance, speed and health.

## Enemy air: dogfights

- **SKORPION gunships** are Meridian attack helicopters that come hunting you from enemy territory. A warning tells you which direction they're coming from.
- **DRAKE fighter jets** are Meridian jets that dogfight with cannon and heat-seeking missiles. They break hard when you get on their tail and drop flares when you fire at them. There are more of them when you're flying the VIPER.
- **Your VIPER wingmen** launch from the carriers and engage them too.
- **Air-to-air missiles (VIPER, key 2):** right-click to lock an aircraft, then fire. When a missile is fired at you, drop flares with **L** (or **F**).
- Enemy aircraft show as red brackets, edge arrows, red icons on the map, and in the target box.

## Paratroopers

- **Press G in the air (above about 40 m)** and a stick of paratroopers jumps out one by one. They free-fall, open their parachutes, drift with the wind and land.
- On the ground they form an Accord squad that heads off to capture the nearest enemy point. Use T on the map to give them a marker.
- If troops are aboard, those are the ones who jump. If not, a fresh 6–12 man airborne stick jumps from any aircraft.
- Drop over land: anyone who drifts into the sea is lost.

## Code map
Everything lives in one module script, split into sections marked `§`:

CORE, NOISE, SETTINGS, INPUT, WORLD, OCEAN, SKY/WEATHER, MODELS, STRUCTURES, FX, HELI (and TILTROTOR), CAMERA, WEAPONS, UNITS, AI, SLING, TROOPS, FARP, CONTRACTS, ECONOMY, SAVE, HUD, MAP, AUDIO, ASSETS, GAME, BOOT.

Entities live in an ID-keyed `Ents` map with serialisable state, ready for future co-op.

The RW procedural asset library is inlined. If it fails, built-in primitive models are used instead.

## Debug
`window.ROTORWASH.dbg` provides `credits()`, `rep(n)`, `god()`, `tick(n)` and `unlockAll()`.

Saves are stored in `localStorage` under `rw_save_v1`. Changes to the quality preset apply after a reload.

## Co-op (2 players online)
- **Host:** on the title screen press **HOST CO-OP** (or **HOST CO-OP** in the pause menu mid-game). A 5-letter **room code** appears at the top of the screen.
- **Wingman:** type that code into the **ROOM CODE** box on the title screen and press **JOIN**. You load into the host's world on the same carrier.
- You fight the same war: the same enemies, bases, battles, captures and enemy jets. Your kills count, enemy fire hits you both, and each of you sees the other's aircraft, shots and explosions.
- A green **◆ HOST / ◆ WINGMAN** tag shows where your partner is, with an edge arrow when they're off screen, and a green dot on the minimap and map.
- The wingman can drop paratroopers (**G** in the air) and call airstrikes (**Y**); both happen in the host's war. Troop loading, sling cargo and contracts are host-only.
- The world keeps running when either player opens a menu. If the host leaves, the wingman carries on solo in that world.
- Works over the internet, peer to peer, using the free PeerJS room service. Use the GitHub Pages link: the Claude artifact preview may block the connection.
