import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

// Integrity of the UI kit (task 11): every sheet in assets/ui has a JSON that matches its PNG, and the
// bitmap fonts Phaser loads are complete and come with their OFL licence files.
const root = fileURLToPath(new URL('../..', import.meta.url));
const ui = `${root}assets/ui/`;
const fonts = `${root}assets/fonts/`;

function pngSize(file: string): { w: number; h: number } {
  const b = readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

interface SheetJson {
  frameWidth: number;
  frameHeight: number;
  frames: number;
  fps: number;
  loop: boolean;
  anchor: { x: number; y: number };
  squashFrames: number[];
  nineSlice?: { left: number; right: number; top: number; bottom: number };
}

describe('UI kit sheets (assets/ui)', () => {
  const pngs = readdirSync(ui).filter((f) => f.endsWith('.png'));

  it('has every piece DESIGN section 9 asks for', () => {
    const names = new Set(pngs.map((f) => f.replace('.png', '')));
    for (const n of ['ui_panel_songket', 'ui_panel_steel', 'ui_panel_marble', 'ui_panel_receipt', 'ui_button_primary', 'ui_button_secondary',
      'ui_button_danger', 'logo_large', 'logo_small', 'ui_cursor_hand', 'ui_touch_left', 'ui_touch_right', 'ui_touch_jump', 'ui_touch_dive',
      'ui_touch_pause', 'icon_heart', 'icon_chef', 'icon_meter', 'icon_combo_flame', 'icon_arrows', 'icon_lock']) {
      expect(names.has(n), n).toBe(true);
    }
    for (const w of ['mantap', 'shiok', 'terbaik', 'fuyoh', 'alamak', 'aiyo', 'pedas', 'chef_amuk', 'puas_hati', 'level_up', 'new_best']) {
      expect(names.has(`ui_callout_${w}`), w).toBe(true);
    }
  });

  it.each(pngs)('%s matches its JSON', (png) => {
    const json = JSON.parse(readFileSync(`${ui}${png.replace('.png', '.json')}`, 'utf8')) as SheetJson;
    const { w, h } = pngSize(`${ui}${png}`);
    expect(w).toBe(json.frameWidth * json.frames);
    expect(h).toBe(json.frameHeight);
    if (json.nineSlice) {
      const { left, right, top, bottom } = json.nineSlice;
      expect(left + right).toBeLessThan(json.frameWidth);
      expect(top + bottom).toBeLessThanOrEqual(json.frameHeight);
    }
  });

  it('keeps the button states in the order the engine expects', () => {
    for (const style of ['primary', 'secondary', 'danger']) {
      const j = JSON.parse(readFileSync(`${ui}ui_button_${style}.json`, 'utf8')) as { states: string[]; frames: number };
      expect(j.states).toEqual(['normal', 'hover', 'pressed', 'focused', 'disabled']);
      expect(j.frames).toBe(5);
    }
  });
});

describe('bitmap fonts (assets/fonts)', () => {
  const manifest = JSON.parse(readFileSync(`${fonts}fonts.json`, 'utf8')) as {
    fonts: Record<string, { role: string; licence: string; licenceFile: string; sizes: Record<string, { png: string; xml: string; digitAdvance: number }> }>;
  };

  it('has a display and a body font, each with an OFL licence file and sizes 8, 12, 16, 24', () => {
    expect(Object.values(manifest.fonts).map((f) => f.role).sort()).toEqual(['body', 'display']);
    for (const f of Object.values(manifest.fonts)) {
      expect(f.licence).toBe('SIL OFL 1.1');
      expect(existsSync(`${root}${f.licenceFile}`)).toBe(true);
      expect(readFileSync(`${root}${f.licenceFile}`, 'utf8')).toContain('SIL OPEN FONT LICENSE Version 1.1');
      expect(Object.keys(f.sizes).sort()).toEqual(['12', '16', '24', '8']);
    }
  });

  it('writes complete BMFont XML with fixed-width digits that points at an existing atlas', () => {
    for (const f of Object.values(manifest.fonts)) {
      for (const s of Object.values(f.sizes)) {
        const xml = readFileSync(`${fonts}${s.xml}`, 'utf8');
        const page = /<page id="0" file="([^"]+)"/.exec(xml)?.[1];
        expect(page).toBeDefined();
        expect(existsSync(`${fonts}bitmap/${page ?? ''}`)).toBe(true);
        for (let c = 32; c < 127; c++) expect(xml, `char ${c}`).toContain(`<char id="${c}" `);
        const digitAdvances = new Set([...xml.matchAll(/<char id="(4[89]|5[0-7])" [^>]*xadvance="(\d+)"/g)].map((m) => m[2]));
        expect([...digitAdvances]).toEqual([String(s.digitAdvance)]);
        const scale = /scaleW="(\d+)" scaleH="(\d+)"/.exec(xml);
        const size = pngSize(`${fonts}bitmap/${page ?? ''}`);
        expect([size.w, size.h]).toEqual([Number(scale?.[1]), Number(scale?.[2])]);
      }
    }
  });
});
