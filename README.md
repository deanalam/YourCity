# YourCity

YourCity is an open-city browser game about being mayor. You walk the streets of Port Margin with five years, $100M and one big problem a year: housing, traffic, a stadium, a budget hole and a river that floods.

Each year you go to where the problem is, hear four people pitch four different plans, and sign up to two of them at the podium. The city around you changes: apartments rise by the station, bus lanes appear, the stadium opens or falls quiet. After five years you face the voters, then see the city you left behind ten years later.

Can you win the election and leave the city better off?

**Play:** https://deanalam.github.io/YourCity/

The first visit downloads about 28 MB. It needs WebGL 2 and a recent Chrome, Edge, Firefox or Safari. If the 3D city cannot start, the page links to a light 2D version, `classic.html`.

## Controls

| | Keyboard and mouse | Phone |
|---|---|---|
| Walk | WASD or arrows | Left stick |
| Run | Hold Shift | Push the stick all the way |
| Look around | Drag | Drag |
| Talk, or sign at the podium | E | Tap the button |
| Take a cab to the next stop | T | Tap the button |
| City books | B | Tap the button |

Passers-by have opinions too. Talking to a few each year helps your approval a little.

## Run it on your computer

Browsers will not load the 3D files from a double-clicked page, so start a small web server in this folder:

```
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Files

- `index.html`: the game's screens, controls and charts
- `game.js`: every number, choice, explanation and rule
- `cast.js`: the people you meet and what they say
- `engine/`: the built 3D city (Godot 4.7.1 for the web)
- `src/godot/`: the 3D city project. `src/build.sh` rebuilds `engine/`
- `src/blender/`: Python scripts that model the city, the vehicles and the people in Blender 5.3
- `src/posters/`: the billboards
- `classic.html`, `city.js`: the 2D version

## Credits and honesty

The body shapes start from the [MakeHuman](https://github.com/makehumancommunity/mpfb2) base mesh, released under CC0. The engine is [Godot](https://godotengine.org/license/), under the MIT license.

The city is made up. The main effects lean on published research, linked in the game, but their sizes are estimates.
