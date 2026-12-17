## SOLO GAME PLAN

**You are Red Terran, bottom-left. Enemy is Blue Terran, top-right (red circle on minimap). Plan name: "TANK HAMMER" — 2-base Marine + Siege Tank push at 6:30, reinforced nonstop until Blue is dead.**

You have no coach. Three rules beat everything else:
1. **Never stop building SCVs** (until ~45) **and never stop producing army.**
2. **Never get supply blocked** — when Food is within 4 of the cap (within 8 after 4:00), build a Depot. After 5:00 build Depots two at a time.
3. **Never run Marines alone into sieged Tanks, a Bunker, or up a ramp.** Tanks go first and siege; Marines stand next to the Tanks.

### Opening (follow the Food count, not the clock)
- **Start:** CC `S` — queue SCVs constantly. All SCVs on minerals.
- **14 food:** Supply Depot (`B` `S`) near the top of your main ramp.
- **16:** Barracks (`B` `B`) near the ramp. Then Refinery (`B` `R`), 3 SCVs on gas.
- **Barracks done:** train 1 Marine (`A`), then add a **Reactor** (`C`). Upgrade the CC to **Orbital Command** (select CC; the HUD shows the key, normally `B`).
- **20:** Command Center (`B` `C`) at the **natural expansion** at the bottom of your ramp. Then a 2nd Depot.
- **22:** Factory (`V` `F`). Then the 2nd Refinery.
- **Factory done:** add a **Tech Lab** (`X`), then **Siege Tanks (`S`) nonstop, forever.**
- **~3:30–4:00:** Barracks #2 and #3. Marines (`A`) nonstop from all of them. Add a Reactor to each when minerals allow.
- When the natural CC finishes: SCVs from both CCs, move ~8 SCVs down to it.
- Whenever minerals are above 400: add another Barracks (up to 5). If gas is above 300: add a 2nd Factory + Tech Lab.

### Control groups and the macro loop
Set once: `Ctrl+1` army (`F2` then `Ctrl+1`, redo after reinforcements), `Ctrl+2` both CCs, `Ctrl+3` all Barracks, `Ctrl+4` Factories.
Rally Barracks and Factories (select them, right-click ground) to the front of your natural.

**Every ~15 seconds, even in the middle of a fight:**
`2` `S` `S` → `3` `A` `A` `A` `A` → `4` `S` → look at Food → Depot if close to cap → `F1` and send idle SCVs to minerals.
Orbital: when it has 50 energy, drop a MULE on a mineral patch (HUD shows the key, normally `E`).

### Before 6:30 — hold, do not attack
Keep all Marines and Tanks at the front of your natural; siege the first Tank there (`E` siege, `D` unsiege).
- **Attacked early (Reapers, Marines, Hellions, SCVs, enemy Bunker near you):** bring every Marine to the fight, build a Bunker (`B` `U`) next to your natural CC and fill it, pull SCVs to fight only if Marines are losing. Kill any enemy building going up near your base with Marines + 6 SCVs immediately. Keep producing; do not skip the Tanks.
- **Air units or invisible attackers killing SCVs:** build an Engineering Bay (`B` `E`), then a Missile Turret (`B` `T`) in each mineral line; keep 6 Marines home; use the Orbital's Scanner Sweep (HUD key) on the spot being hit.

### 6:30 — THE HAMMER (go when the clock hits 6:30 or you have 4 Tanks + 20 Marines, whichever is first)
1. `F2`, `A` + left-click on the minimap just **outside Blue's natural** (not inside their base).
2. Stop one screen short of the first Blue building or Bunker. **Siege all Tanks (`E`).** Marines stay beside the Tanks. Let the Tanks shell everything in range.
3. When nothing in range is left: unsiege (`D`), walk the whole army forward half a screen, siege again. Repeat: natural → ramp → main. Kill Bunkers and Tanks from siege range; never charge them.
4. Change the rally of Barracks and Factories to your siege position so reinforcements stream in. Keep running the macro loop.

### Adapting
- **Blue has sieged Tanks or a walled/bunkered ramp:** do not push Marines in. Siege at the edge of your own range and trade shots; you out-produce them. If Blue has clearly more Tanks, hold your siege line just outside their natural and keep adding Tanks until you have more.
- **Blue comes out to fight you in the open:** siege instantly, Marines in front of the Tanks, fight there.
- **Push is winning (Blue's army is dead):** do NOT pull back. Unsiege and go in: kill production buildings and SCVs, then everything. Blue loses only when **every building** is destroyed — after the main falls, `A`-move to each expansion and scan the minimap for leftover blue dots. Marines can shoot buildings that lift off and float.
- **Push stalls (you lost most Tanks):** fall back to a sieged line outside Blue's natural if you still have 3+ Tanks; otherwise retreat home, hold at your natural, rebuild to 6 Tanks + 30 Marines, and go again. Never trickle units in one at a time — gather, then attack together.
- **Blue counterattacks your base while you are pushing:** defend with newly produced units + a Bunker. Only bring the main army home if a CC is about to die.
- **Floating over 600 minerals at any time:** you are behind on the loop — build 2 Barracks and 2 Depots right now.
- **11:00, no win yet:** stop SCVs, put everything into army, `F2` attack with every unit and keep rallying into Blue's base until the game ends.

## RATIONALE (MATCH NOTES ONLY)

- **Timing, not a rush and not a long macro game.** Astra knows Solo has no coach and will likely prepare for a naive early rush (wall, Bunker, early Tank). A gasless Marine all-in dies to exactly that, while a 12–15 minute three-base game is where Solo drifts and Tandem's live strategist compounds its advantage. A 6:30 two-base Marine-Tank push sits between the two: it arrives before Astra's adaptation loop has paid off, and it is the unit composition that actually breaks walls, Bunkers and small Tank counts.
- **One composition, two production keys.** Marines and Siege Tanks only, no Starport, no upgrades, no Stim. The whole game reduces to a 15-second loop (`2 SS`, `3 AAAA`, `4 S`, check Food) that a no-reasoning operator can keep running under pressure. Supply blocks and idle production are the most likely ways Solo loses, so those rules sit at the top.
- **Tanks make the fight low-micro.** Siege, wait, creep forward is a slow, visually obvious procedure suited to a 10 FPS vision-action model, and it punishes the one thing a coached opponent is most likely to do (turtle behind static defense). The single hard prohibition — Marines never go in alone — removes the most common way such a push throws away its army.
- **Safe opening with an economy behind it.** A standard Barracks–gas–expand opener with Orbital and a home-sieged Tank holds the proxy/Reaper/Hellion cheese Tandem might choose to exploit Solo's lack of scouting interpretation, and means a stalled first push is not game-ending: Solo can rebuild on two bases and re-attack.
- **Adaptation as short if/then triggers tied to visible cues.** Solo cannot reason through branches mid-game, so every contingency is a one-line reaction to something on screen (enemy building near base, SCVs dying to air, minerals over 600, clock at 11:00). The 11:00 all-in guards against drifting into the 15-minute cutoff with an unused bank.
- **Explicit finish instructions.** Terran can lift buildings and the win condition is every structure destroyed; an uncoached operator that wins the fight can still fail to close. The plan tells it to keep going, hunt expansions, and shoot floating buildings.
