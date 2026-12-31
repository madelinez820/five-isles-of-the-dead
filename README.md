# Five Isles of the Dead

Walk across the black water into Arnold Böcklin's *Isle of the Dead*, where every tomb door opens on the same island as he painted it in another year.

[![The shrouded figure in the boat turns towards you, with nothing inside the hood](screenshot.png)](recordings/demo/through-the-door-into-the-lost-painting.mp4)
**[▶ Watch the demo](recordings/demo/through-the-door-into-the-lost-painting.mp4)** (12 seconds)

Böcklin painted this island five times between 1880 and 1886. The page opens on the 1883 painting. Click it and the brushstrokes come apart into a real place, seen from the spot he painted it from. Then you walk.

- **Three doors, five paintings.** Each door is a live window onto the same island in another version's light. Walk through and you are there. A row of the real paintings shows which one you are in and which you have not found yet.
- **The fourth painting was burned in the Second World War.** Only a black-and-white photograph is left, so that island is black and white. The water still remembers the colours. Look straight down into it and it lets you in.
- **Your reflection is the figure in white.** The one in the boat turns to look at you if you come close.
- **The music is Rachmaninoff's *Isle of the Dead*.** He first knew the painting from a black-and-white print, so in the lost world it thins to an old record.

## Run it

```
npm install
npm run dev
```

Open the address it prints. The first load is about 97 MB. A proper graphics card gives the full picture; a small built-in one gets a softer one. Drag to look, click to walk, click a door to go through it. `W A S D` and the arrow keys work too, and Shift is faster.

## How the hard part works

**Finding the island inside a painting.** I measured where the horizon, the quay and the tops of the trees sit in the 1883 scan, and worked out where the painter's eye would have to be. Every cliff, wall and cypress was then placed by shooting a line from that eye through its spot in the picture. That is why the painting and the 3D view line up when one dissolves into the other.

**One island, five kinds of light.** Working out how light bounces around cliffs is slow, so it is done once, ahead of time. For every point on the rock, the computer stores how much of each part of the sky that point can see, as nine numbers. Each painting's sky is boiled down to nine numbers as well. Multiply the two and the whole island is lit by that sky at once, which is why a door can show another year without loading anything.

**The skies are his.** The middle of each sky is cut out of the painting itself. The rest is a photographed sky with its colours moved to match.

**The doors** draw the island a second time, through the doorway, in the other year's light.

**The colours in the lost world's water** come from drawing the reflection with a coloured version's light and leaving it in colour, while everything above the water loses it.

## What inspired it

- Maddy's idea: walk through the *Isle of the Dead* the way [Dreams of Dalí](https://www.youtube.com/watch?v=F1eLeIocAcU) (The Dalí Museum) lets you drift through a Dalí
- Arnold Böcklin, *Die Toteninsel*, five versions, 1880 to 1886
- Sergei Rachmaninoff, *Isle of the Dead*, op. 29 (1909)
- The door in *The Wizard of Oz* that opens on colour, and Magritte's doors that stand in open air

## What doesn't work yet

- Nobody has listened to the music. It was transcribed from the score and played by sampled instruments, checked only by measurement. Some instruments are stand-ins, and it loops the opening 48 bars.
- The recordings here have no sound.
- It was only tested in Chrome on one Linux computer. On its big graphics card it holds 60 frames a second. On its small built-in one it drops to a softer picture by itself and runs at about 26. Phones and other browsers have not been tried.
- The boat and the people cast no shadow on the island, and you can walk through the boat.
- The stone beside the staircase has a ribbed look up close.
- The island behind the painting is invented. Böcklin only ever showed the front.

## Three ideas to take it further

1. A headset version. The scale of the cypresses is the whole point.
2. Step into the boat and be rowed in, facing the figure.
3. A sixth door for the version Böcklin's son Carlo helped paint in 1901, or for the painters who copied it: Dalí, Ernst, Giger.

## Where everything comes from

| What | Source | Licence |
|---|---|---|
| Scans of the five paintings (1880 Basel, 1880 New York, 1883 Berlin, 1884 lost, 1886 Leipzig) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Die_Toteninsel_by_Arnold_B%C3%B6cklin); New York version: The Metropolitan Museum of Art | Public domain; Met image CC0 |
| Rock and ground: marble_cliff_03, marble_cliff_04, marble_cliff_05, worn_rock_natural_01, plastered_stone_wall, forest_ground_04, monastery_stone_floor | [Poly Haven](https://polyhaven.com) | CC0 |
| Clouds: evening_road_01, kloofendal_overcast, scythian_tombs, kloppenheim_03, kloppenheim_07 (puresky) | Poly Haven | CC0 |
| Boulders and plants: boulder_01, namaqualand_boulder_02, rock_moss_set_01, wild_rooibos_bush, shrub_04, periwinkle_plant, grass_medium_02, fern_02 | Poly Haven | CC0 |
| Boat and cloth: rough_linen, wood_peeling_paint_weathered, weathered_planks | Poly Haven | CC0 |
| Island, cypresses, boat, rower, figure | Made for this project with the scripts in `tools/` | |
| Composition | Sergei Rachmaninoff, op. 29, 1909, read from [this score](https://archive.org/details/31761034864975) | Public domain |
| Instruments | [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE), Versilian Studios | CC0 |
| Knock | [Knock on door](https://commons.wikimedia.org/wiki/File:Knock_on_door.wav) by Asud12 | CC0 |
| Sea, wind, footsteps | Synthesised, see `tools/music` | |
| Type | [Old Standard TT](https://fontsource.org/fonts/old-standard-tt) | OFL |
| Code library | [three.js](https://threejs.org) | MIT |

The finished island ships in `public/`. To rebuild it, download the Poly Haven assets above, run `tools/bake.sh`, then `python tools/lod.py public/isle` for the lighter plants.
