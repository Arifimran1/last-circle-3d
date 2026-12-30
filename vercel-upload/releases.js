// Every version of the game, the newest first. The game, the home page and the page "What's new" all read this list.
// For a new version, add a block at the top: number, day, name, a sentence about it, a picture if there is one, and what is new, better or fixed.
// Every text is written twice: English and Bangla.
const releases = [
  {
    version: '1.6', date: '2026-12-31', picture: 'new-season.webp',
    name: ['Season 1', 'সিজন ১'],
    about: ['Win rewards, dance on the podium, and see how you were taken out.', 'পুরস্কার জেতো, পোডিয়ামে নাচো, আর দেখো কীভাবে আউট হলে।'],
    added: [
      ['A season with 30 levels. Each level has a reward: new hats, painted guns, colored shots and smoke, and dances.', '৩০ লেভেলের একটি সিজন। প্রতিটি লেভেলে একটি পুরস্কার: নতুন টুপি, রঙিন বন্দুক, রঙিন গুলি আর ধোঁয়া, আর নাচ।'],
      ['After every match, the first three stand on a podium and the winner dances.', 'প্রতিটি ম্যাচের পর প্রথম তিনজন পোডিয়ামে ওঠে, আর বিজয়ী নাচে।'],
      ['A replay shows the last seconds from the side of whoever killed you. You can skip it or turn it off.', 'কে তোমাকে মেরেছে, রিপ্লেতে তার দিক থেকে শেষ কয়েক সেকেন্ড দেখা যায়। বাদ দিতে বা বন্ধ করতে পারো।'],
      ['Play on several days in a row for more points. One missed day is forgiven.', 'পরপর কয়েক দিন খেললে বেশি পয়েন্ট। এক দিন বাদ গেলে সমস্যা নেই।']
    ],
    better: [['Hats, missions and badges are easier to find: they are all under "Season" in the menu.', 'টুপি, মিশন আর ব্যাজ খুঁজে পাওয়া সহজ: সব মেনুর “সিজন”-এ আছে।']]
  },
  {
    version: '1.5', date: '2026-12-30', picture: 'new-teams.webp',
    name: ['Teams of two', 'দুজনের দল'],
    about: ['Fight side by side with a friend, or with a bot as your partner.', 'বন্ধুর পাশে দাঁড়িয়ে লড়ো, বা একটি বটকে সঙ্গী করে খেলো।'],
    added: [
      ['Choose "Teams of two" in the menu. The last team wins, and nobody can hurt their own partner.', 'মেনুতে “দুজনের দল” বেছে নাও। শেষ দল জেতে, আর নিজের সঙ্গীর ক্ষতি করা যায় না।'],
      ['Without life you are only down. Your partner can stand beside you for three seconds and help you up.', 'জীবন শেষ হলে তুমি শুধু পড়ে যাও। সঙ্গী তিন সেকেন্ড পাশে দাঁড়ালে তোমাকে তুলতে পারে।'],
      ['Show your partner a place or an enemy with Z or the Mark button.', 'Z বা “দেখাও” বোতাম দিয়ে সঙ্গীকে একটি জায়গা বা শত্রু দেখাও।'],
      ['Eight quick phrases with V or the Talk button. Everyone reads them in their own language.', 'V বা “বলো” বোতামে আটটি ছোট কথা। সবাই নিজের ভাষায় পড়ে।'],
      ['A bot fills the empty place in a team. It follows you, helps you up and does what you say.', 'দলে জায়গা খালি থাকলে একটি বট আসে। সে তোমার সাথে চলে, তোমাকে তোলে আর তোমার কথা শোনে।'],
      ['Some bots wear armour. Look for the blue vest.', 'কিছু বট বর্ম পরে। নীল ভেস্ট দেখলেই বুঝবে।'],
      ['A list of all versions, so you can always see what is new.', 'সব সংস্করণের তালিকা, যাতে সব সময় দেখতে পারো নতুন কী আছে।']
    ]
  },
  {
    version: '1.4', date: '2026-12-30', picture: 'new-supplies.webp',
    name: ['Doors, chests and supply drops', 'দরজা, সিন্দুক আর রসদের বাক্স'],
    about: ['More reasons to go inside, and more reasons to come out.', 'ঘরে ঢোকার আরও কারণ, আর বের হওয়ারও।'],
    added: [
      ['Doors open when you walk against them. A closed door stops shots, and nobody can see through it.', 'দরজার দিকে হাঁটলে দরজা খুলে যায়। বন্ধ দরজা গুলি আটকায়, আর ওপারে কিছু দেখা যায় না।'],
      ['Chests in the houses hold ammo, armour and more.', 'বাড়ির সিন্দুকে গুলি, বর্ম আর আরও অনেক কিছু থাকে।'],
      ['A plane drops three boxes with the best things. Orange smoke shows where they land.', 'একটি প্লেন সবচেয়ে ভালো জিনিসের তিনটি বাক্স ফেলে। কমলা ধোঁয়া দেখায় কোথায় নামবে।'],
      ['Armour takes the damage of shots and explosions before your life does.', 'গুলি আর বিস্ফোরণের ক্ষতি আগে বর্মে লাগে, তারপর জীবনে।'],
      ['Sit down while you run, and you slide.', 'দৌড়ানোর সময় বসলে তুমি পিছলে যাও।']
    ]
  },
  {
    version: '1.3', date: '2026-12-30', picture: 'new-map.webp',
    name: ['The big map', 'বড় ম্যাপ'],
    about: ['Almost twice as much land, with high places, tunnels and houses to hide in.', 'প্রায় দ্বিগুণ জায়গা, সাথে উঁচু জায়গা, সুড়ঙ্গ আর লুকানোর মতো বাড়ি।'],
    added: [
      ['Every house is open. Hide inside and shoot through the windows.', 'সব বাড়িতে ঢোকা যায়। ভেতরে লুকাও আর জানালা দিয়ে গুলি করো।'],
      ['Watchtowers and rocky hills to look far.', 'দূরে দেখার জন্য ওয়াচটাওয়ার আর পাথুরে পাহাড়।'],
      ['Ziplines from the high places down to the villages.', 'উঁচু জায়গা থেকে গ্রামে নামার জিপলাইন।'],
      ['Tunnels through the hills.', 'পাহাড়ের ভেতর দিয়ে সুড়ঙ্গ।'],
      ['More cover: hedges, ditches, crates and wrecked cars.', 'আরও আড়াল: ঝোপের বেড়া, নালা, বাক্স আর ভাঙা গাড়ি।']
    ]
  },
  {
    version: '1.2', date: '2026-12-30', picture: 'new-light.webp',
    name: ['Clear hits and new light', 'স্পষ্ট আঘাত আর নতুন আলো'],
    about: ['You always know who shot you, and the valley looks much better.', 'কে গুলি করেছে তা সব সময় জানবে, আর উপত্যকা দেখতে অনেক সুন্দর।'],
    added: [
      ['A red arc shows where a shot came from, and the screen turns red at low life.', 'গুলি কোন দিক থেকে এল তা লাল দাগ দেখায়, আর জীবন কমে গেলে পর্দা লাল হয়।'],
      ['You see who took you out, with which weapon and from how far away.', 'কে তোমাকে মেরেছে, কোন অস্ত্রে আর কত দূর থেকে, তা দেখা যায়।'],
      ['A list shows who took out whom, and every bot has a name.', 'কে কাকে মেরেছে তার তালিকা আছে, আর সব বটের নাম আছে।'],
      ['Mirrors in water and puddles, glowing lamps, sunbeams and richer colours.', 'পানিতে প্রতিবিম্ব, জ্বলজ্বলে বাতি, রোদের রেখা আর গাঢ় রং।']
    ],
    fixed: [['Bots no longer stop shooting after some minutes.', 'কয়েক মিনিট পর বটদের গুলি বন্ধ হয়ে যেত, তা ঠিক হয়েছে।']]
  },
  {
    version: '1.1', date: '2026-12-28',
    name: ['Come back into the match', 'ম্যাচে ফিরে আসা'],
    about: ['Being out early is not the end any more.', 'শুরুতে আউট হলেই আর খেলা শেষ নয়।'],
    added: [['With other people, "Play again" puts you back in the same match during the first five minutes.', 'অন্যদের সাথে খেললে প্রথম পাঁচ মিনিটে “আবার খেলো” চাপলে একই ম্যাচে ফিরবে।']]
  },
  {
    version: '1.0', date: '2026-12-25',
    name: ['The first version', 'প্রথম সংস্করণ'],
    about: ['28 enter. One walks out.', '২৮ জন ঢোকে। একজন বের হয়।'],
    added: [
      ['Play online, with friends, or alone against bots, on computers and phones.', 'কম্পিউটার বা ফোনে অনলাইনে, বন্ধুদের সাথে, বা একা বটদের বিরুদ্ধে খেলো।'],
      ['A new map every match, with a code to play it again.', 'প্রতি ম্যাচে নতুন ম্যাপ, আর আবার খেলার জন্য একটি কোড।'],
      ['Rifle, sniper, shotgun, grenades, smoke bombs and barrels that explode.', 'রাইফেল, স্নাইপার, শটগান, গ্রেনেড, ধোঁয়া বোমা আর বিস্ফোরক ড্রাম।'],
      ['A map of the day, a weekly mode and a leaderboard.', 'আজকের ম্যাপ, সাপ্তাহিক মোড আর লিডারবোর্ড।'],
      ['Daily missions, ranks, badges and hats.', 'প্রতিদিনের মিশন, র‍্যাঙ্ক, ব্যাজ আর টুপি।'],
      ['English and Bangla.', 'ইংরেজি আর বাংলা।']
    ]
  }
];
