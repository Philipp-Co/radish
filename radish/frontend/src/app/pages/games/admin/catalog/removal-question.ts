import { CatalogResource, RemovalImpact } from '../../../../core/api.service';
import { CatalogModel } from './catalog-config';

const LOST_FROM_ARMIES: Record<Exclude<CatalogResource, 'species'>, string> = {
  'unit-types': 'verschwinden alle Einheiten dieses Typs',
  profiles: 'verschwinden alle Entitäten mit diesem Profil',
  weapons: 'verschwindet diese Waffe',
  equipment: 'verschwindet diese Ausrüstung',
};

/**
 * @brief Der Text der Rueckfrage vor dem Loeschen eines Katalogeintrags.
 *
 * @param model Das Katalog-Modell des Eintrags.
 * @param name Der Name des Eintrags.
 * @param impact Die Folgen laut Backend (ApiService.getRemovalImpact).
 * @return Die Frage, dahinter je Folge ein Absatz; was nicht zutrifft, fehlt.
 */
export function removalQuestion(model: CatalogModel, name: string, impact: RemovalImpact): string {
  return [
    `${model.singular} „${name}“ wirklich löschen? Das lässt sich nicht rückgängig machen.`,
    ...effectOnArmies(model.resource, impact),
    ...effectOnGames(impact.games),
    ...effectOnCarriers(impact.opened_entries),
  ].join('\n\n');
}

function effectOnArmies(resource: CatalogResource, impact: RemovalImpact): string[] {
  const armies = `${counted(impact.armies, 'Armee', 'Armeen')} von ${counted(impact.players, 'Spieler', 'Spielern')}`;
  if (resource === 'species') {
    const lost = 'Mit ihr verschwindet alles, was im Katalog zu ihr gehört.';
    return impact.armies > 0 ? [lost, `Gelöscht werden auch ${armies}.`] : [lost];
  }
  return impact.armies > 0 ? [`Aus ${armies} ${LOST_FROM_ARMIES[resource]}.`] : [];
}

function effectOnGames(games: number): string[] {
  const running = `Betroffene Armeen sind gerade in ${counted(games, 'Spiel', 'Spielen')} (Lobby oder laufend).`;
  return games > 0 ? [`${running} Lösche erst danach.`] : [];
}

function effectOnCarriers(openedEntries: string[]): string[] {
  return openedEntries.length > 0 ? [`Danach darf jede Einheit der Spezies tragen: ${openedEntries.join(', ')}.`] : [];
}

function counted(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}
