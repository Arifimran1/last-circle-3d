// The room server of Last Circle 3D. It connects players, passes on what they do, and decides which map a match is played on.
// It does not run the game itself: one of the players (the host) moves the bots.
import { DurableObject } from 'cloudflare:workers';

const most_players = 28, send_every = 80, silent_time = 75000, longest_message = 60000, highest_code = 2147483646;
// What lies on a map: 0 to 2 are snipers, 3 to 5 are shotguns, 6 is the golden chicken, and 7 to 14 are barrels that can explode.
// 15 to 26 are the chests in the houses, and 27 to 29 the boxes that a plane drops.
// "back" is how long it takes until one is there again. The chicken and the barrels stay away much longer.
const finds = 30, chicken = 6, first_chest = 15, find_back = 90000, chicken_back = 600000, chest_back = 150000, most_doors = 80;
// Matches with a circle: how long people can still come in, how long a lost player may take to come back,
// and how close together two players have to be out to share the win.
// Whoever is out can come back into the match until "rejoin_time". After that, being out is final, so the end of a match still counts.
const join_time = 120000, come_back = 10000, same_moment = 600, rejoin_time = 300000;
const server_version = 11; // The game page reads it to know what this server can do. The address of the server shows it too.

function origin_allowed(request, env) {
  const allowed = String(env.ALLOWED_ORIGINS || '').split(',').map(text => text.trim().replace(/\/$/, '')).filter(Boolean);
  return !allowed.length || allowed.includes(request.headers.get('Origin') || '');
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === '/') return new Response(`The room server of Last Circle 3D is running. Version ${server_version}.`);
    if (!origin_allowed(request, env)) return new Response('This website may not use this server.', { status: 403 });
    // Quick play: a room where people are playing and there is still a place.
    if (pathname === '/find') {
      const wish = new URL(request.url).searchParams;
      const room = await env.LOBBY.get(env.LOBBY.idFromName('lobby')).find((/^[2-9]$/.test(wish.get('map')) ? { circle: `CI${wish.get('map')}`, teams: `TE${wish.get('map')}`, weekly: `WE${wish.get('map')}`, endless: `PU${wish.get('map')}` } : { circle: 'CIR', weekly: 'WEK' })[wish.get('mode')] || 'PUB', wish.get('not') || '');
      return Response.json({ room }, { headers: { 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' } });
    }
    if (pathname === '/top') return top_scores(new URL(request.url).searchParams.get('level'), env);
    if (pathname === '/score') return new_score(request, env);
    const name = pathname.match(/^\/room\/([A-Z0-9]{6,12})$/)?.[1];
    if (!name) return new Response('Not found', { status: 404 });
    if (request.headers.get('Upgrade') !== 'websocket') return new Response('This address is only for the game.', { status: 426 });
    return env.ROOMS.get(env.ROOMS.idFromName(name)).fetch(request);
  }
};

// ---- Leaderboard ----
// The boards of endless matches, of matches with one winner, and of the map of the day.
const levels = ['easy', 'normal', 'hard', 'win_easy', 'win_normal', 'win_hard', 'daily'], board_time = 30000, boards = new Map();
const answer = (data, status = 200) => Response.json(data, { status, headers: { 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' } });
const scores_of = env => env.SCORES.get(env.SCORES.idFromName('scores'));

// The board is remembered here for 30 seconds, so many visitors at once are still one question to the database.
async function top_scores(level, env) {
  if (!levels.includes(level)) return answer({ error: 'level' }, 400);
  let board = boards.get(level);
  if (!board || Date.now() - board.at > board_time) {
    board = { at: Date.now(), list: await scores_of(env).top(level) };
    boards.set(level, board);
  }
  return answer(board.list);
}

async function new_score(request, env) {
  if (request.method !== 'POST') return answer({ error: 'method' }, 405);
  const text = await request.text();
  if (text.length > 500) return answer({ error: 'too long' }, 413);
  let score;
  try { score = clean_score(JSON.parse(text)); } catch (error) {}
  if (!score) return answer({ error: 'score' }, 400);
  // A match on the map of the day can go on over midnight. It counts for the day that map belongs to.
  const now = Date.now(), days = [now, now - 86400000].map(day_of), day = score.level === 'daily' ? days.find(date => daily_code(date) === score.code) : days[0];
  if (!day) return answer({ error: 'day' }, 409);
  // Only a name made from the secret key is kept. The address is never stored, only counted for a few minutes.
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(score.key)));
  const person = [...hash.slice(0, 10)].map(n => n.toString(16).padStart(2, '0')).join('');
  const result = await scores_of(env).add(person, request.headers.get('CF-Connecting-IP') || '', score, day);
  if (!result) return answer({ error: 'too many' }, 429);
  if (result.today || result.all) boards.delete(score.level);
  return answer(result);
}

// A score is only taken when a person could really have done it.
export function clean_score(score) {
  if (!score || typeof score !== 'object') return null;
  const { key, level, kills, heads, seconds } = score;
  if (!/^[a-z0-9]{24}$/.test(key) || !levels.includes(level) || ![kills, heads, seconds].every(Number.isInteger)) return null;
  if (kills < 1 || kills > (levels.indexOf(level) > 2 ? 40 : 500) || heads < 0 || heads > kills * 3 + 5 || seconds < 1 || seconds > 6 * 3600 || kills > 4 + seconds / 2) return null;
  return { key, level, kills, heads, seconds, won: levels.indexOf(level) > 2 && score.won === true ? 1 : 0, code: score.code, name: clean_name(score.name) };
}

// Real names such as Dikshit stay allowed.
const rude = /fuck|(?<!k)shit|bitch|cunt|nigg(?:a|er)|fag+ot|whore|slut|rapist|hitler|penis|vagina|porn|asshole|dickhead|pussy|madarc|khank|choda|bokac/;
export function clean_name(name) {
  // Letters that can't be seen or that turn the text around are taken out.
  const clean = [...String(name ?? '').normalize('NFKC').replace(/[\p{C}\p{Zl}\p{Zp}]/gu, '').replace(/\s+/g, ' ').trim()].slice(0, 12).join('').trim();
  const plain = clean.toLowerCase().replace(/[013457@$!]/g, letter => ({ 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', '@': 'a', $: 's', '!': 'i' })[letter]).replace(/[^a-z]/g, '');
  return !clean || rude.test(plain) ? 'Player' : clean;
}

// The day changes at midnight in Bangladesh, which is six hours ahead.
export const day_of = time => new Date(time + 6 * 3600000).toISOString().slice(0, 10);

// The map of the day. The page works it out in exactly the same way.
export function daily_code(day) {
  let mixed = 0x811c9dc5;
  for (const letter of `circle ${day}`) mixed = Math.imul(mixed ^ letter.charCodeAt(0), 0x01000193);
  return ((mixed ^ mixed >>> 15) >>> 0) % highest_code + 1;
}

// The special rule of the week changes every Monday in Bangladesh. The page works it out in exactly the same way.
const weekly_rules = ['heads', 'night', 'giant'];
export const weekly_rule = time => weekly_rules[Math.floor((Math.floor((time + 6 * 3600000) / 86400000) + 3) / 7) % weekly_rules.length];

// The best life of every person: one row for the day and one for all time.
export class Scores extends DurableObject {
  last = new Map(); // When each person sent a score. Kept in memory only.
  busy = new Map(); // How many scores came from one address in ten minutes.
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS scores (level TEXT, day TEXT, person TEXT, name TEXT, kills INTEGER, heads INTEGER, at INTEGER, PRIMARY KEY (level, day, person)) WITHOUT ROWID`);
    if (!this.sql.exec("SELECT 1 FROM pragma_table_info('scores') WHERE name = 'won'").toArray().length) this.sql.exec('ALTER TABLE scores ADD COLUMN won INTEGER NOT NULL DEFAULT 0');
    this.sql.exec('DROP INDEX IF EXISTS best');
    this.sql.exec('CREATE INDEX IF NOT EXISTS best_first ON scores (level, day, kills DESC, won DESC, heads DESC, at)');
  }
  list = (level, day) => this.sql.exec('SELECT person, name, kills, heads, won FROM scores WHERE level = ? AND day = ? ORDER BY kills DESC, won DESC, heads DESC, at LIMIT 20', level, day).toArray();
  top(level) {
    const show = day => this.list(level, day).map(({ name, kills, heads, won }) => ({ name, kills, heads, won }));
    return { today: show(day_of(Date.now())), all: show('all') };
  }
  add(person, address, { level, name, kills, heads, seconds, won }, day) {
    const now = Date.now();
    if (this.last.size > 5000 || this.busy.size > 5000) { this.last.clear(); this.busy.clear(); }
    // One life has to end before the next one starts, so a person can't have lived longer than the time since the last score.
    const before = this.last.get(person);
    if (before && (now - before < 3000 || (now - before) / 1000 < seconds * 0.9 - 5)) return null;
    // Many people can share one address, so this limit is high.
    const count = this.busy.get(address);
    if (count && now - count.from < 600000) { if (++count.scores > 120) return null; } else this.busy.set(address, { from: now, scores: 1 });
    this.last.set(person, now);

    const today = day_of(now), place = {};
    for (const [part, when] of [['today', day], ['all', 'all']]) {
      const [old] = this.sql.exec('SELECT kills, heads, won FROM scores WHERE level = ? AND day = ? AND person = ?', level, when, person).toArray();
      const better = !old || ((kills - old.kills) || (won - old.won) || (heads - old.heads)) > 0;
      if (better) this.sql.exec('INSERT OR REPLACE INTO scores (level, day, person, name, kills, heads, won, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', level, when, person, name, kills, heads, won, now);
      place[part] = better ? this.list(level, when).findIndex(row => row.person === person) + 1 || null : null;
    }
    // Old days are not shown anywhere, so they are thrown away.
    if (this.cleaned !== today) {
      this.cleaned = today;
      this.sql.exec("DELETE FROM scores WHERE day != 'all' AND day < ?", day_of(now - 2 * 86400000));
    }
    return place;
  }
}

const random_name = length => Array.from(crypto.getRandomValues(new Uint8Array(length)), n => 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'[n % 32]).join('');

// Knows how many people are in every open room. Rooms of friends are never in this list.
export class Lobby extends DurableObject {
  // Rooms whose name starts with CI play matches with one winner, TE is the same with teams of two, and WE with the special rule of the week. The others, with PU, are endless.
  // Pages with the large map use names with the version of their map (CI2, CI3, ...), and the oldest pages use CIR, WEK and PUB, because they would see different walls.
  async find(kind, not) {
    const now = Date.now(), rooms = [...await this.ctx.storage.list()].map(([name, value]) => ({ name, ...value }));
    // A room that was only just given to someone may still be empty.
    const open = rooms.filter(room => room.name.startsWith(kind) && room.name !== not && !(now > room.closes) && room.count < most_players && (room.count > 0 || now - room.at < 60000)).sort((a, b) => b.count - a.count);
    const old = rooms.filter(room => !room.count && now - room.at >= 60000).map(room => room.name);
    if (old.length) await this.ctx.storage.delete(old.slice(0, 100));
    if (open.length) return open[0].name;
    const name = `${kind}${random_name(6)}`;
    await this.ctx.storage.put(name, { count: 0, at: now });
    return name;
  }
  // "closes" is when the match in that room can't be joined any more.
  async report(name, count, closes) {
    await this.ctx.storage.put(name, { count, at: Date.now(), ...(closes && { closes }) });
  }
}

// ---- Only well formed data is passed on ----
const number = (value, limit = 1000) => Number.isFinite(value) ? Math.max(-limit, Math.min(limit, value)) : 0;
function clean_player(player, peer) {
  if (!player || typeof player !== 'object' || !new RegExp(`^${peer}_\\d{1,6}$`).test(player.id)) return null;
  return {
    id: player.id, name: String(player.name ?? '').replace(/[\u0000-\u001f\u007f]/g, '').slice(0, 12) || 'Player', type: Math.floor(Math.abs(number(player.type, 3))),
    x: number(player.x), y: number(player.y), z: number(player.z), angle: number(player.angle), pitch: number(player.pitch), low: number(player.low, 1), shooting: !!player.shooting,
    weapon: player.weapon === 1 ? 1 : 0, ...(Number.isInteger(player.shots) && { shots: number(player.shots, 1e6) }), thrown: clean_throw(player.thrown),
    // Newer pages also send these. An older page doesn't know them and leaves them alone, so "weapon" stays as it was.
    ...([0, 1, 2].includes(player.gun) && { gun: player.gun }), ...(clean_throw(player.smoke) && { smoke: clean_throw(player.smoke) }),
    ...(clean_emote(player.emote) && { emote: clean_emote(player.emote) }),
    // In a team: lying on the ground, how far the help is, the last phrase and the last mark on the map.
    ...(player.down === 1 && { down: 1, help: Math.max(0, number(player.help, 1)) }), ...(clean_words(player.say) && { say: clean_words(player.say) }), ...(clean_mark(player.mark) && { mark: clean_mark(player.mark) }), ...(player.kills > 0 && Number.isInteger(player.kills) && { kills: number(player.kills) }), ...(player.gold === true && { gold: true }), ...(player.zip === 1 && { zip: 1 }), ...(player.slide === 1 && { slide: 1 }), ...(clean_shield(player.shield) && { shield: clean_shield(player.shield) }),
    ...(player.hat > 0 && Number.isInteger(player.hat) && { hat: number(player.hat, 50) }),
    // The rewards of the season that somebody wears: paint of the gun, color of the shots, color of the smoke, and the dance.
    ...(Array.isArray(player.wear) && player.wear.length === 4 && player.wear.every(n => Number.isInteger(n) && n >= 0 && n <= 50) && { wear: player.wear })
  };
}
// Armour: from which amount of damage on it begins, and how much it can take.
const clean_shield = shield => Array.isArray(shield) && shield.length === 2 && shield.every(Number.isFinite) ? [number(shield[0], 1e7), Math.max(0, number(shield[1], 100))] : null;
// A grenade: which throw it is, where it starts and how fast it flies.
function clean_throw(thrown) {
  if (!thrown || typeof thrown !== 'object' || !Number.isInteger(thrown.n)) return null;
  return { n: number(thrown.n, 1e6), x: number(thrown.x, 200), y: number(thrown.y, 200), z: number(thrown.z, 200), dx: number(thrown.dx, 40), dy: number(thrown.dy, 40), dz: number(thrown.dz, 40) };
}
// A wave, a laugh or a dance: which one it is, and a number that is new every time.
const clean_emote = emote => emote && Number.isInteger(emote.n) && [0, 1, 2].includes(emote.kind) ? { n: number(emote.n, 1e6), kind: emote.kind } : null;
// A phrase is only a number, so every page shows it in its own language.
const clean_words = words => words && Number.isInteger(words.n) && Number.isInteger(words.kind) && words.kind >= 0 && words.kind < 8 ? { n: number(words.n, 1e6), kind: words.kind } : null;
const clean_mark = mark => mark && Number.isInteger(mark.n) ? { n: number(mark.n, 1e6), enemy: mark.enemy === 1 ? 1 : 0, x: number(mark.x, 200), y: number(mark.y, 200), z: number(mark.z, 200) } : null;
const clean_bots = bots => Array.isArray(bots) && bots.length <= most_players ? bots.map(bot => Array.isArray(bot) ? bot.slice(0, 11).map(value => number(value, 1e6)) : [0, 0, 0, 0]) : null;
function clean_hits(hits) {
  const clean = {};
  if (hits && typeof hits === 'object') Object.entries(hits).slice(0, 2500).forEach(([id, value]) => { if (/^[a-z0-9_]{3,24}$/.test(id) && Number.isFinite(value)) clean[id] = value; });
  return clean;
}

// Who made the last hit on somebody, and who took out whom. A page knows this only for its own hits, so it tells the others.
const an_id = id => typeof id === 'string' && /^[a-z0-9_]{3,24}$/.test(id), a_way = how => Number.isInteger(how) && how >= 0 && how <= 6;
function clean_by(by) {
  const clean = {};
  if (by && typeof by === 'object') Object.entries(by).slice(0, 40).forEach(([id, told]) => { if (an_id(id) && Array.isArray(told) && an_id(told[0]) && a_way(told[1])) clean[id] = [told[0], told[1], told[2] ? 1 : 0]; });
  return clean;
}
const clean_log = log => Array.isArray(log) ? log.slice(-30).filter(line => Array.isArray(line) && Number.isInteger(line[0]) && an_id(line[1]) && (line[2] === '' || an_id(line[2])) && a_way(line[3]))
  .map(([n, victim, by, how, head]) => [number(n, 1e12), victim, by, how, head ? 1 : 0]) : [];

export class Room extends DurableObject {
  people = new Map(); // One for each connection: who they are and the last thing they sent.
  left = new Map(); // The hits of people who left. Without them, everyone they hurt would be healthy again.
  taken = {}; // When each sniper, each shotgun, the golden chicken, each barrel and each chest of this map is back.
  doors = new Set(); // The doors that are open. All others are closed.
  changed = new Set();
  gone = [];
  out = new Map(); // Who is out of this match with a circle, and since when. They can come back for some time.
  away = new Map(); // Players who lost their connection a moment ago. They may still come back.
  bots_left = null;
  bot_teams = new Set(); // The teams that still have a bot in the match.
  end_timer = null;
  match = null;
  host = null;
  name = null;
  timer = null;

  constructor(ctx, env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => {
      this.match = await ctx.storage.get('match') || null;
      this.name = await ctx.storage.get('name') || null;
      // After a pause this object starts again without its memory. The players are still connected and send everything again.
      ctx.getWebSockets().forEach(socket => {
        const saved = socket.deserializeAttachment();
        if (!saved) return;
        this.people.set(socket, this.new_person(saved));
        if (saved.out && saved.out === this.match?.id) this.out.set(saved.peer, { at: 0, name: 'Player' });
        this.send(socket, { t: 'again' });
      });
    });
  }
  new_person = ({ peer, joined }) => ({ peer, joined, heard: Date.now(), player: null, bots: null, hits: {}, seen: true, starting: 0, count: 0, second: 0, news: {} });

  async fetch(request) {
    const url = new URL(request.url), key = url.searchParams.get('key') || '';
    if (!/^[a-z0-9]{16,40}$/.test(key)) return new Response('Bad key', { status: 400 });
    // The key is a secret of the player's page. Everyone else only sees a name made from it, so nobody can take over a place.
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key))), peer = [...hash.slice(0, 5)].map(n => n.toString(16).padStart(2, '0')).join('');
    const name = url.pathname.split('/').pop();
    if (this.name !== name) { this.name = name; await this.ctx.storage.put('name', name); }

    const [client, server] = Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(server);
    // The same page again, after its connection was lost: the old connection is not needed any more.
    const before = [...this.people].find(([, person]) => person.peer === peer);
    if (before) { this.people.delete(before[0]); this.close(before[0], 4001, 'connected again'); }
    if (this.people.size >= most_players) {
      this.close(server, 4003, 'full');
      return new Response(null, { status: 101, webSocket: client });
    }
    const person = this.new_person({ peer, joined: before?.[1].joined ?? Date.now() });
    this.away.delete(peer);
    server.serializeAttachment({ peer, joined: person.joined, ...(this.out.has(peer) && { out: this.match?.id }) });
    this.people.set(server, person);
    this.left.delete(peer);
    this.choose_host();
    const people = {};
    this.left.forEach((hits, id) => people[id] = { hits });
    this.people.forEach(other => { if (other !== person) people[other.peer] = { player: other.player, bots: other.peer === this.host ? other.bots : null, hits: other.hits }; });
    this.send(server, { t: 'hello', version: server_version, peer, host: this.host, match: this.match_now(), out: this.out.has(peer), people });
    this.tell_lobby();
    return new Response(null, { status: 101, webSocket: client });
  }

  match_now = () => this.match && {
    id: this.match.id, code: this.match.code, age: (Date.now() - this.match.began) / 1000, taken: this.taken_now(), doors: [...this.doors],
    ...(this.circle() && { mode: 'circle', ...(this.match.rule && { rule: this.match.rule }), entered: this.match.entered.length, over: this.match.over || null, ...(this.match.teams && { teams: true, seats: this.match.entered }) })
  };
  circle = () => this.match?.mode === 'circle';
  // Everyone has a seat in the order of coming in. Two seats next to each other are one team, and a bot sits where nobody has come in.
  team_of = peer => this.match.entered.indexOf(peer) >> 1;
  may_play = peer => !this.circle() || (this.match.entered.includes(peer) && !this.out.has(peer));
  taken_now = () => Object.fromEntries(Object.entries(this.taken).map(([item, back]) => [item, (back - Date.now()) / 1000]).filter(([, left]) => left > 0));
  send(socket, message) {
    try { socket.send(typeof message === 'string' ? message : JSON.stringify(message)); } catch (error) {}
  }
  close(socket, code, reason) {
    try { socket.close(code, reason); } catch (error) {}
  }
  tell_lobby() {
    const closes = this.circle() && !this.match.over ? this.match.began + join_time - 5000 : 0;
    if (/^(PUB|CIR|WEK|(PU|CI|WE|TE)[2-9]).{6}$/.test(this.name || '')) this.ctx.waitUntil(this.env.LOBBY.get(this.env.LOBBY.idFromName('lobby')).report(this.name, this.people.size, closes));
  }

  async webSocketMessage(socket, text) {
    const person = this.people.get(socket);
    if (!person) return;
    if (typeof text !== 'string' || text.length > longest_message) return this.drop(socket, 4000, 'too much');
    const now = Date.now(), second = Math.floor(now / 1000);
    if (person.second !== second) { person.second = second; person.count = 0; }
    if (++person.count > 40) { if (person.count > 400) this.drop(socket, 4000, 'too much'); return; }
    person.heard = now;
    let message;
    try { message = JSON.parse(text); } catch (error) { return; }
    if (message?.t === 'start') return this.start(socket, person, message);
    if (message?.t === 'p') this.update(socket, person, message);
    if (message?.t === 'take') this.take(socket, person, message);
    if (message?.t === 'door') this.door(person, message);
  }

  // Two players can reach for the same thing. Whoever asks first gets it.
  take(socket, person, { m, item }) {
    if (!this.match || m !== this.match.id || !person.player || !Number.isInteger(item) || item < 0 || item >= finds) return;
    if (this.taken[item] > Date.now()) return;
    // In a match with one winner, a chest can only be opened once.
    const back = item >= first_chest && !this.circle() ? chest_back : item >= chicken ? chicken_back : find_back;
    this.taken[item] = Date.now() + back;
    this.send(socket, { t: 'yours', item });
    const text = JSON.stringify({ t: 'taken', item, left: back / 1000 });
    this.people.forEach((other, line) => this.send(line, text));
  }

  // Everyone hears about a door in the same order, so it is open or closed for all of them.
  door(person, { m, i, open }) {
    if (!this.match || m !== this.match.id || !person.player || !Number.isInteger(i) || i < 0 || i >= most_doors || typeof open !== 'boolean' || this.doors.has(i) === open) return;
    if (open) this.doors.add(i); else this.doors.delete(i);
    const text = JSON.stringify({ t: 'door', i, open });
    this.people.forEach((other, line) => this.send(line, text));
  }

  // Someone wants to play. While others are playing they join that match, and otherwise a new match starts with their map.
  async start(socket, person, { code, mode, rule, teams }) {
    // Someone who is still making the map counts as playing.
    const now = Date.now(), { peer } = person;
    const running = this.match && !this.match.over && [...this.people.values()].some(other => other !== person && (other.player || now - other.starting < 30000));
    if (!running) {
      if (!Number.isInteger(code) || code < 1 || code > highest_code) return;
      const kind = this.name.length > 6 ? this.name.slice(0, 2) : '', with_circle = kind ? kind !== 'PU' : mode === 'circle';
      // In public rooms the week decides about the special rule, and with friends the player who starts.
      const special = kind === 'WE' ? weekly_rule(now) : !kind && with_circle && weekly_rules.includes(rule) ? rule : null, in_teams = kind ? kind === 'TE' : with_circle && !special && teams === true;
      this.match = { id: random_name(10), code, began: now, ...(with_circle && { mode: 'circle', entered: [peer] }), ...(special && { rule: special }), ...(in_teams && { teams: true }) };
      this.left.clear();
      this.out.clear();
      this.away.clear();
      this.taken = {};
      this.doors.clear();
      this.bots_left = null;
      this.bot_teams.clear();
      this.people.forEach((other, line) => {
        other.player = null; other.bots = null; other.hits = {}; other.news = { player: null, hits: {} };
        other.starting = 0;
        this.remember(line, other);
        this.changed.add(other);
      });
      this.choose_host();
      this.people.forEach((other, line) => { if (other !== person) this.send(line, { t: 'new', ...this.match_now() }); });
      this.send_soon();
    } else if (this.circle() && mode && !this.match.entered.includes(peer) && now - this.match.began < join_time) {
      // In the first two minutes, people can still come in. They take the place of a bot.
      this.match.entered.push(peer);
      if (this.match.teams) {
        const text = JSON.stringify({ t: 'seats', m: this.match.id, seats: this.match.entered });
        this.people.forEach((other, line) => { if (other !== person) this.send(line, text); });
      }
      this.send_soon();
    } else if (this.circle() && mode && this.out.has(peer) && now - this.match.began < rejoin_time) {
      // Someone who was out comes back with a new life. No other bot has to go for that.
      this.out.delete(peer);
      this.remember(socket, person);
    }
    // Everyone else can only watch. An old page doesn't know about the circle, so it can't play in such a match.
    const watch = !this.may_play(peer);
    if (!watch) person.starting = now;
    this.send(socket, { t: 'match', ...this.match_now(), joined: !!running, watch });
    await this.ctx.storage.put('match', this.match);
    if (this.circle()) this.tell_lobby();
  }
  // Kept with the connection, so it is still known after a pause of this object.
  remember(socket, { peer, joined }) {
    try { socket.serializeAttachment({ peer, joined, ...(this.out.has(peer) && { out: this.match.id }) }); } catch (error) {}
  }

  update(socket, person, { m, player, bots, hits, seen, by, log }) {
    // Anything about an older match is not used.
    const here = !!this.match && m === this.match.id, circle = this.circle();
    person.seen = seen !== false;
    if (player !== undefined || !here) {
      const next = here && this.may_play(person.peer) ? clean_player(player, person.peer) : null;
      if (next || person.player) person.news.player = next;
      if (circle && person.player && !next) {
        this.out.set(person.peer, { at: Date.now(), name: person.player.name });
        this.remember(socket, person);
      }
      person.player = next;
      if (next) person.starting = 0;
    }
    if (here && hits && (!circle || this.match.entered.includes(person.peer))) person.news.hits = person.hits = clean_hits(hits);
    // These are only passed on. Whoever comes later doesn't need them.
    if (here && (!circle || this.match.entered.includes(person.peer))) {
      if (by) person.news.by = clean_by(by);
      if (log) person.news.log = clean_log(log);
    }
    this.choose_host();
    if (here && bots && person.peer === this.host) {
      person.bots = clean_bots(bots);
      if (person.bots) {
        person.news.bots = person.bots;
        // The fourth number says if a bot is still in the match.
        this.bots_left = person.bots.filter(bot => bot[3] === 0).length;
        if (this.match.teams) this.bot_teams = new Set(person.bots.flatMap((bot, i) => bot[3] === 0 ? [i >> 1] : []));
      }
    }
    if (Object.keys(person.news).length) {
      this.changed.add(person);
      this.send_soon();
    }
    if (circle) this.check_end();
  }

  // ---- The end of a match with a circle ----
  still_in() {
    const now = Date.now(), list = [...this.people.values()].filter(person => person.player || (now - person.starting < 60000 && this.may_play(person.peer)));
    return [...list.map(person => ({ peer: person.peer, name: person.player?.name || 'Player' })), ...[...this.away].map(([peer, { name }]) => ({ peer, name }))];
  }
  // How many are left: teams in a match with teams, and otherwise everyone counts.
  sides_left() {
    const people = this.still_in();
    if (!people.length) return 0;
    if (this.bots_left === null) return most_players;
    return this.match.teams ? new Set([...people.map(({ peer }) => this.team_of(peer)), ...this.bot_teams]).size : people.length + this.bots_left;
  }
  // It is over when one is left, or when only bots are left. Two players can be out at almost the same time, so it waits a moment.
  check_end() {
    if (!this.circle() || this.match.over || this.end_timer) return;
    const at_end = () => this.sides_left() < 2;
    if (!at_end()) return;
    const { id } = this.match;
    this.end_timer = setTimeout(() => {
      this.end_timer = null;
      if (this.match?.id === id && !this.match.over && at_end()) this.end_match();
    }, same_moment);
  }
  end_match() {
    let winners = this.still_in();
    if (!winners.length && !this.bots_left) {
      const last = Math.max(...[...this.out.values()].map(({ at }) => at));
      winners = [...this.out].filter(([, { at }]) => at && last - at <= same_moment).map(([peer, { name }]) => ({ peer, name }));
    }
    // A team wins together, also when one of the two is out already.
    if (this.match.teams && winners.length) {
      const teams = new Set(winners.map(({ peer }) => this.team_of(peer)));
      this.out.forEach(({ name }, peer) => { if (teams.has(this.team_of(peer)) && !winners.some(winner => winner.peer === peer)) winners.push({ peer, name }); });
    }
    this.match.over = { winners };
    const text = JSON.stringify({ t: 'over', m: this.match.id, winners });
    this.people.forEach((person, socket) => this.send(socket, text));
    this.ctx.waitUntil(this.ctx.storage.put('match', this.match));
    this.tell_lobby();
  }

  // The host moves the bots. It stays the same as long as that player is playing and can see the game.
  choose_host() {
    const playing = [...this.people.values()].filter(person => person.player), able = playing.filter(person => person.seen);
    const next = able.some(person => person.peer === this.host) ? this.host : (able.length ? able : playing).sort((a, b) => a.joined - b.joined)[0]?.peer || null;
    if (next === this.host) return;
    this.host = next;
    this.send_soon();
  }

  // Everything that happened in a short time is sent together, which is much less work than passing on every message.
  send_soon() {
    this.timer ??= setTimeout(() => {
      this.timer = null;
      const now = Date.now(), people = {};
      this.people.forEach((person, socket) => { if (now - person.heard > silent_time) this.drop(socket, 4002, 'silent'); });
      this.changed.forEach(person => { people[person.peer] = person.news; person.news = {}; });
      const text = JSON.stringify({ t: 'u', host: this.host, people, ...(this.circle() && { entered: this.match.entered.length }), ...(this.gone.length && { gone: this.gone }) });
      this.changed.clear();
      this.gone = [];
      this.people.forEach((person, socket) => this.send(socket, text));
    }, send_every);
  }

  drop(socket, code, reason) {
    this.close(socket, code, reason);
    this.leave(socket);
  }
  leave(socket) {
    const person = this.people.get(socket);
    if (!person) return;
    this.people.delete(socket);
    this.changed.delete(person);
    if (Object.keys(person.hits).length) {
      this.left.set(person.peer, person.hits);
      // Many people can come and go in a long match. The oldest ones are added together.
      if (this.left.size > 40) {
        const [[a, first], [b, second]] = this.left;
        Object.entries(first).forEach(([id, value]) => second[id] = (second[id] || 0) + value);
        this.left.delete(a);
        this.gone.push({ peer: a }, { peer: b, hits: second });
      }
      this.gone.push({ peer: person.peer, hits: person.hits });
    } else this.gone.push({ peer: person.peer });
    if (!this.people.size) this.left.clear();
    if (this.circle() && person.player && !this.match.over) {
      const { id } = this.match, { peer } = person, lost = { name: person.player.name };
      this.away.set(peer, lost);
      setTimeout(() => {
        // The connection can be back by now, or lost once more.
        if (this.match?.id !== id || this.away.get(peer) !== lost) return;
        this.out.set(peer, { at: 0, name: lost.name });
        this.away.delete(peer);
        this.check_end();
      }, come_back);
    }
    this.choose_host();
    this.send_soon();
    this.tell_lobby();
  }
  webSocketClose(socket, code) {
    this.close(socket, code === 1005 || code === 1006 ? 1000 : code, '');
    this.leave(socket);
  }
  webSocketError(socket) {
    this.leave(socket);
  }
}
