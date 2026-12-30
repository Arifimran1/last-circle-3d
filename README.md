# Last Circle 3D

A 3D battle royale shooter that runs in the browser, on computers and phones. Up to 28 players enter a match, a circle closes in, and the last one alive wins. Bots fill the empty places.

**[Play it now](https://last-circle-3d-one.vercel.app/)**: no install and no account. **[What's new](https://last-circle-3d-one.vercel.app/whats-new.html)** lists every version.

![A soldier in an autumn valley with a church, a barn and hay bales](vercel-upload/assets/share.jpg)

## Features

- **Online multiplayer** with public rooms, private rooms for friends, and solo play against bots
- **Generated maps** of 240 by 240 metres: a six-character code always builds the same valley, so maps can be shared
- **Open houses, tunnels and watchtowers:** every ground floor can be entered, tunnels lead through the hills, and ziplines run from high places down to the villages
- **Doors, chests and supply drops:** a closed door stops shots and looks, chests in the houses hold ammo and armour, and a plane drops three boxes with the best things
- **Armour and sliding:** armour takes damage before life does, some bots wear it too, and a player who sits down while running slides
- **Teams of two:** a partner can help a fallen player up, mark places and enemies, and send short messages that everyone reads in their own language. A bot fills an empty place in a team and follows orders
- **Four kinds of match:** one winner, teams of two, endless, and a weekly mode with a changing rule
- **Come back after being out:** with other people, "Play again" puts a player back in the same match during the first five minutes
- **Map of the day** with its own leaderboard
- **Rifle, sniper, shotgun, grenades, smoke bombs** and barrels that explode
- **Clear hits:** arcs show where a shot came from, the screen turns red at low life, and a list shows who took out whom
- **Seasons:** 30 levels in eight weeks, with hats, painted guns, colored shots and smoke, and dances as rewards. They only change how a player looks
- **Replay and podium:** the last seconds from the side of whoever took you out, and a podium for the first three
- **Daily missions, days in a row, ranks, badges and hats**
- **Light effects:** physically based materials, mirrors in water and puddles, glowing lamps, sunbeams and colour grading, all written for this game. Slow devices switch them off by themselves
- **Touch controls** for phones and tablets
- **English and Bangla**

## Controls

| Key | Action |
|---|---|
| W A S D or arrow keys | Move |
| Shift | Run |
| Mouse | Turn and aim |
| Left click or F | Shoot |
| Right mouse button | Sniper scope |
| Space | Jump |
| C or Ctrl | Sit or stand, and slide while running |
| X | Open or close a door |
| Z or middle mouse button | In a team: mark a place or an enemy |
| V, then 1 to 8 | In a team: send a phrase |
| R | Reload |
| Q, mouse wheel or 1 2 3 | Change weapon |
| G / E | Grenade / smoke bomb |
| T Y U | Wave, laugh, dance |
| P / M | Auto play / sound |
| Esc | Settings |

On a phone, the left thumb moves and the right thumb aims. The other actions have buttons.

## How it works

| Part | Built with |
|---|---|
| Game | JavaScript, three.js r128, jQuery 3.7.1. One HTML file, no build step |
| Room server | Cloudflare Workers, Durable Objects, WebSockets |
| Leaderboard | SQLite in a Durable Object |
| Hosting | Vercel (pages), Cloudflare (server) |

- **Maps need no download.** Each browser builds the map from its code with a seeded random generator.
- **The circle needs no network messages.** Its position comes from the map code and its size from the age of the match.
- **One player's browser moves the bots.** The server chooses that player and passes the data on.
- **The server decides who won,** and gives a player who loses the connection 10 seconds to come back.

**Known limit:** each browser reports the damage it did, so the server can't fully prevent cheating.

## Project structure

```
vercel-upload/
  index.html        Home page
  game.html         The whole game
  whats-new.html    Every version and what is new in it
  releases.js       The list of versions. A new version goes at the top
  assets/           Pictures and font
room-server/
  src/index.js      Rooms, lobby and leaderboard
  wrangler.jsonc    Cloudflare settings
```

## Run it on your computer

You need Node.js. Start the room server:

```bash
cd room-server
npm run dev
```

In a second terminal, from the project folder:

```bash
npx serve vercel-upload
```

Open the address it shows and add `/game.html`. On `localhost` the game uses the local room server. To play alone, you don't need the server: open `/game.html?play=alone`.

## Deploy your own

1. Put your website's address in `ALLOWED_ORIGINS` in `room-server/wrangler.jsonc`.
2. Run `npm run deploy` in `room-server`.
3. Put the server's address in `room_server` in `vercel-upload/game.html`.
4. Upload the `vercel-upload` folder to Vercel.

## Author

Imran Arif, [github.com/Arifimran1](https://github.com/Arifimran1)

The Archivo font has its own license, in `vercel-upload/assets/archivo-license.txt`.
