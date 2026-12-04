/** Every player-facing string lives here (AGENTS.md §8). */
export const en = {
  title: 'MAMAK MANIA',
  bootPlaceholder: 'Boot scene placeholder',

  // Callouts (SPEC §11, Malay/Manglish)
  callout: {
    perfect:    'MANTAP!',
    combo2:     'SHIOK!',
    combo3:     'TERBAIK!',
    catch:      'FUYOH!',
    bombHit:    'ALAMAK!',
    drop:       'AIYO!',
    hurry:      'CEPAT SIKIT!',
    bossAmuk:   'CHEF AMUK!',       // phase 2
    bossClear:  'PUAS HATI!',       // phase 2
    newBest:    'REKOD BARU!',
    gameOver:   'GAME OVER LAH!',
  },

  // HUD
  hud: {
    score:   'SCORE',
    lives:   'LIVES',
    level:   'LEVEL',
    combo:   'COMBO',
  },

  // Banners
  levelUp:   'LEVEL UP!',
  gameOver:  'GAME OVER',
  retry:     'RETRY',
  menu:      'MENU',

  // Food names (Malay)
  items: {
    roti_canai:  'Roti Canai',
    roti_telur:  'Roti Telur',
    nasi_lemak:  'Nasi Lemak',
    satay:       'Satay',
    teh_tarik:   'Teh Tarik',
    golden_roti: 'Roti Emas',
    bomb:        'Mercun Bola',
  },

  // Screens
  pause:     'PAUSED',
  resume:    'RESUME',
  settings:  'SETTINGS',
  howToPlay: 'HOW TO PLAY',
  highScores: 'HIGH SCORES',
  modeSelect: 'SELECT MODE',
  rotate:    'ROTATE YOUR PHONE',
  enterInitials: 'ENTER YOUR INITIALS',

  // Modes
  modes: {
    mamak:      'MAMAK MODE',
    pasarMalam: 'PASAR MALAM',
    locked:     'LOCKED — score 2000 to unlock',
  },

  // Phase 3 items (Malay)
  pasarItems: {
    apam_balik:    'Apam Balik',
    keropok_lekor: 'Keropok Lekor',
    roti_john:     'Roti John',
    burger_special: 'Burger Special',
    cendol:        'Cendol',
    golden_apam:   'Apam Emas',
    durian:        'Durian',
    cili_padi:     'Cili Padi',
  },
} as const;
