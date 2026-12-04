import { AdminMap, AdminMapInput, MapPosition } from '../../../../core/api.service';

/*
 * Der Stand einer Karte im Editor (MapEditComponent), als unveränderliche
 * Werte: jede Änderung liefert einen neuen Entwurf, damit ein Signal sie sieht.
 * Prüfen, ob das Spiel die Karte so laden würde, tut das Backend
 * (radish/backend/api/domain/maps/rules.py); seine Meldungen zeigt der Editor.
 */

/** Grenzen einer Karte wie im Backend (api/models/limits.py) und im Spiel (RAD_WORLD_WIDTH/HEIGHT). */
export const MAP_WIDTH_MAX = 16;
export const MAP_HEIGHT_MAX = 16;
export const MAP_Z_MAX = 9;
export const MAP_NAME_MAX_LENGTH = 128;

/** Das Feld ohne Gelände: hat keine Höhe und kann kein Siegfeld sein. */
export const VOID_TERRAIN = 'void';

/**
 * Die Farbe jedes Tile-Typs, wie der Client den Würfel zeichnet, wenn der Typ
 * kein Bild hat (radish/client/src/view/rendering/iso_tile/*.c, *_TOP_COLOR) --
 * damit die Karte im Editor so aussieht wie im Spiel ohne Bilder.
 */
export const TERRAIN_COLORS: Record<string, string> = {
  void: 'rgb(40, 40, 40)',
  ground: 'rgb(181, 155, 110)',
  water_shallow: 'rgb(110, 180, 220)',
  mud: 'rgb(110, 85, 55)',
  meadow: 'rgb(130, 190, 90)',
  forest: 'rgb(40, 110, 50)',
  water_deep: 'rgb(30, 70, 150)',
  city: 'rgb(150, 150, 145)',
  road: 'rgb(85, 85, 90)',
  fortification: 'rgb(95, 105, 60)',
  dragons_teeth: 'rgb(150, 150, 140)',
  high_grass: 'rgb(70, 130, 45)',
};

/** Ein Typ, den der Client nicht kennt, erscheint dort magenta -- hier ebenso. */
export function terrainColor(code: string): string {
  return TERRAIN_COLORS[code] ?? 'rgb(255, 0, 255)';
}

export interface MapCell {
  terrain: string;
  z: number;
  victory: boolean;
}

export interface MapDraft {
  name: string;
  /** cells[y][x], von oben nach unten, in der Zeile von links nach rechts. */
  cells: MapCell[][];
}

/** Was ein Klick auf ein Feld tut. */
export type MapTool =
  | { kind: 'terrain'; terrain: string }
  | { kind: 'height'; z: number }
  | { kind: 'victory' };

export function draftWidth(draft: MapDraft): number {
  return draft.cells[0]?.length ?? 0;
}

export function draftHeight(draft: MapDraft): number {
  return draft.cells.length;
}

/** Eine neue Karte, ganz aus "terrain", alles auf Höhe 0, ohne Siegfelder. */
export function blankDraft(width: number, height: number, terrain: string): MapDraft {
  return { name: '', cells: grid(width, height, () => blankCell(terrain)) };
}

export function draftFromMap(map: AdminMap): MapDraft {
  const victory = new Set(map.victory_tiles.map(key));
  return {
    name: map.name,
    cells: map.rows.map((row, y) =>
      row.map((terrain, x) => ({ terrain, z: map.heights[y]?.[x] ?? 0, victory: victory.has(key({ x, y })) })),
    ),
  };
}

export function draftToInput(draft: MapDraft): AdminMapInput {
  const victoryTiles: MapPosition[] = [];
  draft.cells.forEach((row, y) =>
    row.forEach((cell, x) => {
      if (cell.victory) {
        victoryTiles.push({ x, y });
      }
    }),
  );
  return {
    name: draft.name.trim(),
    rows: draft.cells.map((row) => row.map((cell) => cell.terrain)),
    heights: draft.cells.map((row) => row.map((cell) => cell.z)),
    victory_tiles: victoryTiles,
  };
}

/** Ob zwei Entwürfe dieselbe Karte speichern würden. */
export function sameMap(a: MapDraft, b: MapDraft): boolean {
  return JSON.stringify(draftToInput(a)) === JSON.stringify(draftToInput(b));
}

/**
 * Neue Größe: was oben links liegt, bleibt; neue Felder werden "terrain",
 * Felder außerhalb fallen weg.
 */
export function resizeDraft(draft: MapDraft, width: number, height: number, terrain: string): MapDraft {
  return { ...draft, cells: grid(width, height, (x, y) => draft.cells[y]?.[x] ?? blankCell(terrain)) };
}

/** Jedes Feld wird "terrain" auf Höhe 0, ohne Siegfelder. */
export function fillDraft(draft: MapDraft, terrain: string): MapDraft {
  return { ...draft, cells: grid(draftWidth(draft), draftHeight(draft), () => blankCell(terrain)) };
}

/** Das Feld (x, y) nach "tool"; derselbe Entwurf, wenn sich nichts ändert. */
export function applyTool(draft: MapDraft, x: number, y: number, tool: MapTool): MapDraft {
  const cell = draft.cells[y]?.[x];
  if (!cell) {
    return draft;
  }
  const next = changedCell(cell, tool);
  if (next.terrain === cell.terrain && next.z === cell.z && next.victory === cell.victory) {
    return draft;
  }
  return {
    ...draft,
    cells: draft.cells.map((row, rowY) => (rowY === y ? row.map((old, colX) => (colX === x ? next : old)) : row)),
  };
}

function changedCell(cell: MapCell, tool: MapTool): MapCell {
  switch (tool.kind) {
    case 'terrain':
      // Wo kein Gelände ist, gibt es weder Höhe noch Siegfeld.
      return tool.terrain === VOID_TERRAIN ? blankCell(VOID_TERRAIN) : { ...cell, terrain: tool.terrain };
    case 'height':
      return cell.terrain === VOID_TERRAIN ? cell : { ...cell, z: tool.z };
    case 'victory':
      return cell.terrain === VOID_TERRAIN ? cell : { ...cell, victory: !cell.victory };
  }
}

function blankCell(terrain: string): MapCell {
  return { terrain, z: 0, victory: false };
}

function grid(width: number, height: number, cell: (x: number, y: number) => MapCell): MapCell[][] {
  return Array.from({ length: height }, (_, y) => Array.from({ length: width }, (__, x) => cell(x, y)));
}

function key(position: MapPosition): string {
  return `${position.x},${position.y}`;
}
