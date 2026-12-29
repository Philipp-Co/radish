import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

export interface GameListEntry {
  name: string;
  player_count: number;
  /** Keine der beiden Armeen darf mehr Punkte kosten. */
  points_limit: number;
}

/**
 * Eine Seite der Spieleliste, siehe radish/backend/api/interfaces/player/views/client_views.py,
 * GameListView. page ist die tatsaechlich gelieferte Seite (ab 1) -- das
 * Backend korrigiert eine zu grosse oder ungueltige Seite selbst.
 */
export interface GameListPage {
  games: GameListEntry[];
  count: number;
  page: number;
  page_size: number;
}

/**
 * Wo ein Spiel steht, siehe radish/backend/api/models/game_status.py, GameStatus: in
 * der Lobby, oder laufend, sobald der Host es gestartet und die
 * Spielinstanz es aufgesetzt hat.
 */
export type GameStatus = 'lobby' | 'running';

export interface GameDetail {
  id: number;
  name: string;
  host_identifier: string;
  second_player_identifier: string | null;
  points_limit: number;
  host_army_name: string | null;
  second_player_army_name: string | null;
  status: GameStatus;
  /** Ob der angemeldete Nutzer Host ist -- nur der kann das Spiel starten. */
  is_host: boolean;
  /** Die Armee des angemeldeten Nutzers; ohne Wahl null. */
  own_army_id?: number | null;
}

/** @brief Ein anderer Spieler: oeffentliche Kennung und Name (interfaces/social/identities.py). */
export interface PlayerIdentity {
  identifier: string;
  name: string;
}

/** @brief Beziehungen des angemeldeten Spielers, je nach Name sortiert (friend_views.py, FriendListView). */
export interface FriendLists {
  friends: PlayerIdentity[];
  /** Anfragen an den Spieler. */
  incoming: PlayerIdentity[];
  /** Anfragen des Spielers, noch unbeantwortet. */
  outgoing: PlayerIdentity[];
  ignored: PlayerIdentity[];
}

/** @brief Eine Chatnachricht (chat_views.py, ChatMessageDocument); sender ist die Kennung des Absenders. */
export interface ChatMessage {
  id: number;
  sender: string;
  text: string;
  /** Zeitpunkt in ISO 8601. */
  sent_at: string;
}

/** @brief Ein Spieler, von dem Nachrichten warten, mit der neuesten davon (chat_views.py, ChatListView). */
export interface Chat {
  player: PlayerIdentity;
  last_message: ChatMessage;
}

/** @brief So viele Zeichen darf eine Nachricht haben (models/social/chat_message.py). */
export const CHAT_TEXT_MAX_LENGTH = 128;

/** @brief Ein Beitrag der Community, wie ihn News und "Radish sucht" gleich liefern; der Text ist reiner Text. */
export interface Post {
  id: number;
  title: string;
  text: string;
}

/** @brief Was ein Admin an einem Beitrag der Community eingibt. */
export type PostInput = Pick<Post, 'title' | 'text'>;

/** @brief Ein Eintrag der News (radish/backend/api/domain/news/entries.py, NewsEntryDocument). */
export interface NewsEntry extends Post {
  /** Ab wann Leser den Eintrag sehen, in ISO 8601; liegt bei geplanten Eintraegen in der Zukunft. */
  published_at: string;
}

/** @brief Was ein Admin an einem News-Eintrag eingibt (interfaces/news/serializers/news_entry_serializer.py). */
export type NewsInput = Pick<NewsEntry, 'title' | 'text' | 'published_at'>;

/**
 * @brief Eine Seite der News, der neueste Eintrag zuerst (interfaces/news/views/public_views.py, NewsListView).
 *
 * page ist die tatsaechlich gelieferte Seite (ab 1): Eine zu grosse korrigiert das Backend auf die letzte.
 */
export interface NewsPage {
  news: NewsEntry[];
  count: number;
  page: number;
  page_size: number;
}

/** @brief So viele Zeichen darf der Titel eines News-Eintrags haben (models/news/news_entry.py). */
export const NEWS_TITLE_MAX_LENGTH = 128;

/** @brief So viele Zeichen darf der Text eines News-Eintrags haben (models/news/news_entry.py). */
export const NEWS_TEXT_MAX_LENGTH = 4096;

/** @brief Ein Topic des Forums (radish/backend/api/domain/forum/topics.py, TopicDocument). */
export interface ForumTopic {
  id: number;
  name: string;
  description: string;
  /** Geschlossene Threads zaehlen nicht mit. */
  open_thread_count: number;
}

/** @brief Was ein Forum-Admin an einem Topic eingibt (interfaces/forum/serializers/topic_serializer.py). */
export type ForumTopicInput = Pick<ForumTopic, 'name' | 'description'>;

/** @brief Ein Thread in der Liste seines Topics (domain/forum/threads.py, ThreadSummary). */
export interface ForumThreadSummary {
  id: number;
  topic_id: number;
  title: string;
  description: string;
  author_name: string;
  /** Ob der angemeldete Nutzer der Autor ist. */
  is_author: boolean;
  /** Dann kommen keine Posts mehr dazu, und nur Forum-Admins loeschen noch. */
  is_closed: boolean;
  created_at: string;
  /** Wann der Autor den Text zuletzt geaendert hat; null, wenn nie. */
  updated_at: string | null;
  post_count: number;
}

/** @brief Ein einzelner Thread samt Inhalt (domain/forum/threads.py, ThreadDocument). */
export interface ForumThread extends ForumThreadSummary {
  content: string;
}

/** @brief Was der Autor an einem Thread eingibt (interfaces/forum/serializers/thread_serializer.py). */
export type ForumThreadInput = Pick<ForumThread, 'title' | 'description' | 'content'>;

/** @brief Eine Seite der Threads eines Topics, der neueste zuerst; page ist die tatsaechlich gelieferte. */
export interface ForumThreadPage {
  threads: ForumThreadSummary[];
  count: number;
  page: number;
  page_size: number;
}

/** @brief Ein Post unter einem Thread (domain/forum/posts.py, PostDocument). */
export interface ForumPost {
  id: number;
  content: string;
  author_name: string;
  /** Ob der angemeldete Nutzer der Autor ist. */
  is_author: boolean;
  created_at: string;
  updated_at: string | null;
  /** Ids der angehaengten Bilder, das aelteste zuerst; jedes liefert ApiService.forumAttachmentBlob. */
  attachments: string[];
}

/** @brief Was der Autor an einem Post eingibt (interfaces/forum/serializers/post_serializer.py). */
export type ForumPostInput = Pick<ForumPost, 'content'>;

/** @brief Eine Seite der Posts eines Threads, der aelteste zuerst; page ist die tatsaechlich gelieferte. */
export interface ForumPostPage {
  posts: ForumPost[];
  count: number;
  page: number;
  page_size: number;
}

/** @brief Eine Regel oder Konsequenz des Forums (domain/forum/numbered_entries.py, NumberedEntryDocument). */
export interface ForumNumberedEntry {
  id: number;
  /** Vergibt ein Forum-Admin; Luecken sind erlaubt. */
  number: number;
  name: string;
  description: string;
}

/** @brief Was ein Forum-Admin daran eingibt (interfaces/forum/serializers/numbered_entry_serializer.py). */
export type ForumNumberedEntryInput = Pick<ForumNumberedEntry, 'number' | 'name' | 'description'>;

/** @brief Die hoechste Nummer eines Eintrags, die niedrigste ist 1 (radish/backend/api/models/forum/numbered_entry.py). */
export const FORUM_ENTRY_NUMBER_MAX = 999;

/** @brief Der freie Text oben auf der Regelseite (domain/forum/rules_intro.py, RulesIntroDocument); leer, wenn es keinen gibt. */
export interface ForumRulesIntro {
  content: string;
}

/** @brief So viele Zeichen duerfen die Texte des Forums haben (radish/backend/api/models/forum/). */
export const FORUM_MAX_LENGTH = {
  topicName: 128,
  topicDescription: 1024,
  entryName: 128,
  entryDescription: 1024,
  rulesIntro: 4096,
  threadTitle: 128,
  threadDescription: 512,
  threadContent: 8192,
  postContent: 4096,
} as const;

/** @brief Wie viele Bilder ein Post hoechstens hat und wie gross eines sein darf (models/forum/attachment.py). */
export const FORUM_ATTACHMENTS = { maxCount: 5, maxBytes: 5 * 1024 * 1024 } as const;

/** @brief Die Werte des Impressums (domain/impressum/details.py, ImpressumDocument); nie Gespeichertes ist leer. */
export interface Impressum {
  name: string;
  street: string;
  city: string;
  represented_by: string;
  phone: string;
  email: string;
  register_court: string;
  register_number: string;
  vat_id: string;
  responsible_name: string;
  responsible_street: string;
  responsible_city: string;
}

/** @brief So viele Zeichen darf ein Wert des Impressums haben (models/impressum/impressum.py). */
export const IMPRESSUM_VALUE_MAX_LENGTH = 128;

/** @brief Die Werte der Datenschutzseite (domain/datenschutz/details.py); nie Gespeichertes ist leer. */
export interface Datenschutz {
  officer_name: string;
  officer_email: string;
}

/** @brief So lang darf der Name des Datenschutzbeauftragten sein (models/datenschutz/datenschutz.py). */
export const OFFICER_NAME_MAX_LENGTH = 128;

/** @brief Eine Lizenz der Seite "Lizenzen" (domain/lizenzen/licenses.py, LicenseDocument). */
export interface License {
  id: number;
  name: string;
  usage: string;
  license: string;
  license_url: string;
}

/** @brief Was ein Admin zu einer neuen Lizenz eingibt (interfaces/lizenzen/serializers/license_serializer.py); alles ist Pflicht. */
export type LicenseInput = Omit<License, 'id'>;

/** @brief So viele Zeichen duerfen Name, Verwendung und Lizenz haben (models/lizenzen/license.py). */
export const LICENSE_VALUE_MAX_LENGTH = 128;

/** @brief So viele Zeichen darf die Adresse des Lizenztexts haben (models/lizenzen/license.py). */
export const LICENSE_URL_MAX_LENGTH = 512;

/** @brief Ein Beitrag von "Radish sucht" (domain/wanted/posts.py, WantedPostDocument). */
export interface WantedPost extends Post {
  /** Zeitpunkt des Erstellens in ISO 8601; bleibt beim Aendern gleich. */
  created_at: string;
}

/** @brief So viele Zeichen darf der Titel eines Beitrags haben (models/wanted/wanted_post.py). */
export const WANTED_TITLE_MAX_LENGTH = 128;

/** @brief So viele Zeichen darf der Text eines Beitrags haben (models/wanted/wanted_post.py). */
export const WANTED_TEXT_MAX_LENGTH = 1024;

/** Ein registrierter Game-Server, siehe radish/backend/api/interfaces/admin/views/admin_views.py. */
export interface GameServerEntry {
  id: number;
  name: string;
  /** Muss keine IP sein -- siehe radish/backend/api/models/game_server.py, GameServer.address. */
  address: string;
  port: number;
  is_occupied: boolean;
}

/**
 * Katalog, aus dem Armeen zusammengestellt werden -- siehe
 * radish/backend/api/interfaces/player/views/army_views.py, CatalogView. Nur lesend; gepflegt wird
 * er spaeter ueber eigene Admin-Schnittstellen.
 */
export interface EntityProfile {
  id: number;
  name: string;
  health: number;
  armor: number;
  toughness: number;
  strength: number;
  accuracy: number;
  equipment_slots: number;
  /** Waffenslots je Klasse: Standard, schwer, super-schwer. */
  weapon_slots: number;
  heavy_weapon_slots: number;
  super_heavy_weapon_slots: number;
  cost: number;
  /** Wie viele Entitaeten einer Einheit dieses Profil mindestens/hoechstens haben. */
  min_count: number;
  max_count: number;
}

export interface UnitType {
  id: number;
  name: string;
  min_entities: number;
  max_entities: number;
  /**
   * Hoechstzahl schwerer bzw. super-schwerer Waffen je Einheit, ueber alle
   * Entitaeten zusammen; null = keine Grenze (nur die Slots der Profile).
   */
  max_heavy_weapons: number | null;
  max_super_heavy_weapons: number | null;
  /** Wie viele andere Einheiten dieser Typ transportieren kann (0 = keine). */
  transport_capacity: number;
  /** Ob Einheiten dieses Typs Ziele einnehmen koennen. */
  can_capture_objectives: boolean;
  /** Bewegungsradius in Feldern. */
  movement: number;
  /** Sichtweite in Feldern (waagerecht plus senkrecht), 0..255. */
  sight_range: number;
  /**
   * Bild im Spiel: der Schluessel eines Einheitenbildes, z.B. "heavy_tank".
   * Leer, solange es keins gibt -- dann zeichnet der Client ein Rechteck.
   */
  sprite: string;
  profiles: EntityProfile[];
}

/**
 * Klasse einer Waffe -- bestimmt, welche Slots des Entitaetsprofils sie
 * belegt (weapon_slots, heavy_weapon_slots, super_heavy_weapon_slots).
 * Alle Waffen traegt eine einzelne Entitaet.
 */
export type WeaponClass = 'standard' | 'heavy' | 'super_heavy';

export const WEAPON_CLASS_LABELS: Record<WeaponClass, string> = {
  standard: 'Waffe',
  heavy: 'Schwere Waffe',
  super_heavy: 'Super-schwere Waffe',
};

/**
 * Wer einen Katalogeintrag (Waffe, Ausruestung) tragen darf: jede Entitaet
 * eines dieser Einheitentypen und jede mit einem dieser Profile. Beide leer
 * = jede Entitaet der Spezies (siehe radish/backend/api/models/
 * profile_restricted.py).
 */
export interface ProfileRestricted {
  unit_type_ids: number[];
  profile_ids: number[];
}

export interface Weapon extends ProfileRestricted {
  id: number;
  name: string;
  weapon_class: WeaponClass;
  shots: number;
  strength: number;
  /** 0 = keine Mindestreichweite. */
  min_range: number;
  max_range: number;
  armor_penetration: number;
  /** Feuert im Spiel nur, wenn die Einheit vorbereitet ist (einen Zug stillstand). */
  requires_preparation: boolean;
  /**
   * Feuert im Spiel ohne eigene Sichtlinie auf ein Feld, das eine andere
   * eigene Einheit sieht; Gelaende und Einheiten dazwischen halten sie nicht auf.
   */
  indirect_fire: boolean;
  cost: number;
}

/**
 * Feste Aenderungen (auch negativ) an der Entitaet, die den Gegenstand
 * traegt: die ersten fuenf an den Werten ihres Profils, die weapon_* an
 * jeder ihrer Waffen (Reichweite = Maximalreichweite).
 */
export interface EquipmentModifiers {
  health_modifier: number;
  armor_modifier: number;
  toughness_modifier: number;
  strength_modifier: number;
  accuracy_modifier: number;
  weapon_shots_modifier: number;
  weapon_strength_modifier: number;
  weapon_range_modifier: number;
  weapon_armor_penetration_modifier: number;
}

export interface Equipment extends EquipmentModifiers, ProfileRestricted {
  id: number;
  name: string;
  cost: number;
}

export interface SpeciesCatalog {
  id: number;
  name: string;
  unit_types: UnitType[];
  weapons: Weapon[];
  equipment: Equipment[];
}

/** @brief Was ein Admin zu einem Eintrag gepflegt hat; ohne Text ist er leer, ohne Bild ist image_id null. */
export interface FactionFluff {
  text: string;
  image_id: string | null;
}

/** @brief Eine Fraktion in der Liste, image_id ist ihr Banner (interfaces/fraktionen/presentation.py, FactionDocument). */
export type FactionEntry = Pick<FactionPage, 'name' | 'image_id'>;

/** @brief Eine Einheit einer Fraktion; die Ids nennen, was mindestens eines ihrer Profile tragen kann. */
export interface FactionUnit extends Omit<UnitType, 'sprite'>, FactionFluff {
  weapon_ids: number[];
  equipment_ids: number[];
}

/** @brief Eine Waffe einer Fraktion mit Werten, Text und Bild. */
export type FactionWeapon = Omit<Weapon, keyof ProfileRestricted> & FactionFluff;

/** @brief Ein Gegenstand einer Fraktion mit Modifikatoren, Text und Bild. */
export type FactionEquipment = Omit<Equipment, keyof ProfileRestricted> & FactionFluff;

/** @brief Eine Fraktion mit ihrem ganzen Arsenal, je Liste nach Namen (presentation.py, FactionPageDocument). */
export interface FactionPage extends FactionFluff {
  name: string;
  units: FactionUnit[];
  weapons: FactionWeapon[];
  equipment: FactionEquipment[];
}

/** @brief Wovon ein Artikel handelt (radish/backend/api/models/fraktionen/article.py, ArticleKind). */
export type FactionArticleKind = 'faction' | 'unit' | 'weapon' | 'equipment';

/**
 * @brief Text und Bild zu einer Fraktion oder einem Eintrag ihres Arsenals (domain/fraktionen/articles.py, ArticleDocument).
 *
 * Mit dem Armeekatalog verbinden ihn nur die Namen; name ist bei der Fraktion selbst leer.
 */
export interface FactionArticle extends FactionFluff {
  id: number;
  kind: FactionArticleKind;
  faction: string;
  name: string;
}

/** @brief Was ein Fluff-Admin an einem Artikel eingibt (interfaces/fraktionen/serializers/article_serializer.py). */
export type FactionArticleInput = Pick<FactionArticle, 'kind' | 'faction' | 'name' | 'text'>;

/** @brief Grenzen der Artikel; fuer die Fraktion selbst gelten eigene (radish/backend/api/models/fraktionen/article.py). */
export const FACTION_ARTICLE_LIMITS = {
  nameLength: 255,
  factionTextLength: 8192,
  entryTextLength: 2048,
  bannerBytes: 20 * 1024 * 1024,
  entryImageBytes: 5 * 1024 * 1024,
} as const;

export interface ArmyListEntry {
  id: number;
  name: string;
  species_id: number;
  species_name: string;
  unit_count: number;
  /** Summe aus den Katalogpreisen, siehe radish/backend/api/models/army.py, Army.total_cost. */
  total_cost: number;
}

/** Eine Entitaet einer Einheit; Waffen je Klasse und Ausruestung nach Slot geordnet. */
export interface ArmyUnitEntity {
  profile_id: number;
  weapon_ids: number[];
  heavy_weapon_ids: number[];
  super_heavy_weapon_ids: number[];
  equipment_ids: number[];
}

/** Wie vom Backend geliefert: zusaetzlich mit den berechneten Kosten. */
export interface ArmyUnitEntityDetail extends ArmyUnitEntity {
  total_cost: number;
}

export interface ArmyUnitDetail extends ArmyUnit {
  entities: ArmyUnitEntityDetail[];
  total_cost: number;
}

export interface ArmyUnit {
  unit_type_id: number;
  entities: ArmyUnitEntity[];
}

/** Eingabe fuer Anlegen und Speichern -- immer der vollstaendige Stand. */
export interface ArmyInput {
  name: string;
  species_id: number;
  units: ArmyUnit[];
}

export interface ArmyDetail extends ArmyInput {
  id: number;
  species_name: string;
  units: ArmyUnitDetail[];
  total_cost: number;
}

/**
 * Katalog-Pflege mit der Rolle "Admin-Armee" unter api/armies/admin/catalog/ (siehe radish/backend/
 * api/interfaces/armies/views/catalog_views.py). in_use: der Eintrag steckt in mindestens einer Armee
 * -- aendern und loeschen laesst er sich trotzdem, getRemovalImpact nennt vorher die Folgen.
 */
export type CatalogResource = 'species' | 'unit-types' | 'profiles' | 'weapons' | 'equipment';

const CATALOG_URL = '/api/armies/admin/catalog';

const CATALOG_LIST_KEYS: Record<CatalogResource, string> = {
  species: 'species',
  'unit-types': 'unit_types',
  profiles: 'profiles',
  weapons: 'weapons',
  equipment: 'equipment',
};

export interface AdminSpecies {
  id: number;
  name: string;
}

export interface AdminEntityProfile extends EntityProfile {
  unit_type_id: number;
  unit_type_name: string;
  species_id: number;
  species_name: string;
  in_use: boolean;
}

export interface AdminUnitType {
  id: number;
  species_id: number;
  species_name: string;
  name: string;
  min_entities: number;
  max_entities: number;
  /**
   * Hoechstzahl schwerer bzw. super-schwerer Waffen je Einheit, ueber alle
   * Entitaeten zusammen; null = keine Grenze (nur die Slots der Profile).
   */
  max_heavy_weapons: number | null;
  max_super_heavy_weapons: number | null;
  /** Wie viele andere Einheiten dieser Typ transportieren kann (0 = keine). */
  transport_capacity: number;
  /** Ob Einheiten dieses Typs Ziele einnehmen koennen. */
  can_capture_objectives: boolean;
  /** Bewegungsradius in Feldern. */
  movement: number;
  /** Sichtweite in Feldern (waagerecht plus senkrecht), 0..255. */
  sight_range: number;
  /**
   * Bild im Spiel: der Schluessel eines Einheitenbildes, z.B. "heavy_tank".
   * Leer, solange es keins gibt -- dann zeichnet der Client ein Rechteck.
   */
  sprite: string;
  in_use: boolean;
  profiles: AdminEntityProfile[];
}

export interface AdminWeapon extends Weapon {
  species_id: number;
  species_name: string;
  in_use: boolean;
}

export interface AdminEquipment extends Equipment {
  species_id: number;
  species_name: string;
  in_use: boolean;
}

/**
 * Ein Tile-Typ mit seinen Werten (api/admin/terrain/, siehe radish/backend/
 * api/interfaces/admin/views/admin_views.py, AdminTerrainTypeListView). Die Typen stehen fest --
 * geaendert werden nur die Werte; sie gelten ab dem naechsten Spielstart.
 */
export interface AdminTerrainType {
  /** Der Typ, wie ihn das Spiel kennt, z.B. "forest". Nicht aenderbar. */
  code: string;
  /** Bezeichnung fuer den Adminbereich, z.B. "Wald". */
  label: string;
  /** MV: um wie viele Felder das Feld die Bewegungsreichweite aendert. */
  movement_modifier: number;
  /** CV: um wie viel das Feld einen Treffer auf eine Einheit darauf erschwert. */
  cover: number;
  /** Ob eine Einheit das Feld betreten oder darauf aufgestellt werden darf. */
  impassable: boolean;
  /** Ob das Feld die direkte Sicht auf die Felder dahinter versperrt. */
  blocks_sight: boolean;
  /** Das Bild statt des Wuerfels, eine PNG aus "images"; null fuer keins. */
  image_id: number | null;
  /** Die hochgeladenen PNGs des Typs (ohne ihre Bytes). */
  images: AdminSpriteImage[];
  /** Was auf dem Feld steht, in der Reihenfolge, in der es gezeichnet wird -- hoechstens zwei. */
  decor: AdminTerrainDecor[];
}

/**
 * Eine Dekoration eines Tile-Typs (radish/backend/api/models/terrain_decor.py):
 * eine PNG des Typs im selben Rahmen wie das Feld, verschoben um offset_x nach
 * rechts und offset_y nach unten (je -128 bis 128), wahlweise vor den Figuren.
 */
export interface AdminTerrainDecor {
  image_id: number;
  offset_x: number;
  offset_y: number;
  in_front: boolean;
}

/** Wie ein Tile-Typ aussieht, auf einmal gesetzt (setTerrainLook). */
export interface AdminTerrainLook {
  image_id: number | null;
  decor: AdminTerrainDecor[];
}

export type AdminTerrainValues = Pick<
  AdminTerrainType,
  'movement_modifier' | 'cover' | 'impassable' | 'blocks_sight'
>;

/** Ein Feld einer Karte in Weltkoordinaten: x die Stelle in der Zeile, y die Zeile von oben. */
export interface MapPosition {
  x: number;
  y: number;
}

/**
 * Eine Karte, wie sie gespeichert wird (api/admin/maps/, siehe radish/backend/
 * api/domain/maps/document.py): das Gelände Zeile für Zeile als Codes der
 * Tile-Typen (AdminTerrainType.code), die Höhe jedes Feldes (0–9) im selben
 * Raster und die Siegfelder. Breite und Höhe ergeben sich aus "rows".
 */
export interface AdminMapInput {
  /** Eindeutig, höchstens 128 Zeichen, kein "/" -- die Karte wird über ihn angesprochen. */
  name: string;
  rows: string[][];
  heights: number[][];
  victory_tiles: MapPosition[];
}

/** Eine Karte, wie die API sie liefert: dazu Breite und Höhe. */
export interface AdminMap extends AdminMapInput {
  width: number;
  height: number;
}

/**
 * @brief Was das Loeschen eines Katalogeintrags bewirkt (AdminRemovalImpactView in
 * radish/backend/api/interfaces/armies/views/catalog_views.py).
 */
export interface RemovalImpact {
  armies: number;
  players: number;
  /** Spiele, in der Lobby oder laufend, mit einer der betroffenen Armeen. */
  games: number;
  /** Namen von Waffen und Ausruestung, die danach jede Einheit der Spezies tragen darf. */
  opened_entries: string[];
}

/** Filter fuer listCatalogEntries; search sucht im Namen (ohne Gross-/Kleinschreibung). */
export interface CatalogFilter {
  species?: number;
  unit_type?: number;
  weapon_class?: WeaponClass;
  search?: string;
}

/**
 * Animationen eines Einheitenbildes, wie in der sprite.json. Aufbau und Abbau
 * ('prepare', 'unprepare') sind freiwillig: ohne sie hat die Einheit keine.
 */
export type SpriteAnimation = 'turn' | 'aim' | 'move' | 'fire' | 'destroyed' | 'prepare' | 'unprepare';
/** Blickrichtung auf dem Bildschirm; leer bei der Drehung (ein Atlas fuer alle). */
export type SpriteFacing = '' | 'sw' | 'se' | 'ne' | 'nw';

/** Eine hochgeladene PNG eines Einheitenbildes (ohne ihre Bytes). */
export interface AdminSpriteImage {
  id: number;
  /** Dateiname im Ordner des Bildes, z.B. "turn.png". */
  name: string;
  width: number;
  height: number;
  sha256: string;
}

/**
 * Ein Atlas: welche PNG eine Animation in einer Richtung zeigt und wie sie
 * aufgeteilt ist. Drehungen (turn, aim) nennen vier Schluesselbilder, Folgen
 * Bilder je Sekunde.
 */
export interface AdminSpriteAtlas {
  animation: SpriteAnimation;
  facing: SpriteFacing;
  image_id: number;
  frame_width: number;
  frame_height: number;
  frame_count: number;
  key_frames: number[] | null;
  fps: number | null;
}

/** Die Werte eines Bildes, die sich aendern lassen -- ohne Schluessel. */
export interface AdminSpriteValues {
  anchor_x: number;
  anchor_y: number;
  draw_width: number;
  own_shadow: boolean;
  step_ms: number | null;
  turn_ms: number | null;
  aim_ms: number | null;
  aim_hold_ms: number | null;
}

/** Ein hochgeladenes Einheitenbild (radish/backend/api/interfaces/admin/views/admin_sprite_views.py). */
export interface AdminSprite extends AdminSpriteValues {
  id: number;
  key: string;
  images: AdminSpriteImage[];
  atlases: AdminSpriteAtlas[];
  /** Ob alle Atlanten da und gueltig sind -- erst dann ist es im Spiel. */
  complete: boolean;
  /** Was fehlt oder nicht stimmt, je ein Satz. */
  problems: string[];
  /** Die Einheitentypen, die es nennen, als "Name (Spezies)". */
  used_by: string[];
  updated_at: string;
}

/** Arten von Effekten; bisher nur Explosionen. */
export type EffectKind = 'explosion';
/** Die Arten mit Bezeichnung fuer den Adminbereich. */
export const EFFECT_KINDS: { kind: EffectKind; label: string }[] = [{ kind: 'explosion', label: 'Explosion' }];
/** Bezeichnung einer Art; unbekannte so, wie das Backend sie nennt. */
export function effectKindLabel(kind: string): string {
  return EFFECT_KINDS.find((entry) => entry.kind === kind)?.label ?? kind;
}
/** Blickrichtung eines Effekt-Atlas auf dem Bildschirm, wie bei den Einheitenbildern. */
export type EffectFacing = 'sw' | 'se' | 'ne' | 'nw';

/**
 * Ein Atlas eines Effekts: welche PNG er in einer Richtung zeigt, wie groß
 * eine Zelle ist, ab welcher Zelle (zeilenweise von links oben) wie viele
 * Bilder folgen und wo der Einschlag in der Zelle liegt (Anteil an Breite/Hoehe).
 */
export interface AdminEffectAtlas {
  facing: EffectFacing;
  image_id: number;
  frame_width: number;
  frame_height: number;
  first_frame: number;
  frame_count: number;
  anchor_x: number;
  anchor_y: number;
}

/** Die Werte eines Effekts, die sich aendern lassen -- ohne Schluessel. */
export interface AdminEffectValues {
  kind: EffectKind;
  draw_width: number;
  duration_ms: number;
}

/** Ein Effekt, etwa eine Explosion (radish/backend/api/interfaces/admin/views/). */
export interface AdminEffect extends AdminEffectValues {
  id: number;
  key: string;
  images: AdminSpriteImage[];
  atlases: AdminEffectAtlas[];
  /** Ob alle vier Richtungen da und gueltig sind -- erst dann ist er im Spiel. */
  complete: boolean;
  /** Was fehlt oder nicht stimmt, je ein Satz. */
  problems: string[];
  updated_at: string;
}

/**
 * Duenner Wrapper um die Matchmaking-Endpunkte unter api/client/ (siehe
 * radish/backend/api/interfaces/player/views/client_views.py, urls.py). stream/ und state/
 * existieren serverseitig zwar schon (teils noch als Platzhalter, siehe
 * dortige Docstrings), sind hier aber bewusst noch nicht angebunden. Das
 * eigentliche Ingame-Geschehen (frueher: command/) laeuft inzwischen ueber
 * den WebSocket (siehe core/game-socket.service.ts, radish/backend/api/
 * consumers.py).
 */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  listGames(page = 1): Observable<GameListPage> {
    return this.http.get<GameListPage>('/api/client/games/', { params: { page } });
  }

  /** Das offene Spiel genau dieses Namens, egal auf welcher Seite es stuende. */
  findGame(name: string): Observable<GameListEntry | null> {
    return this.http
      .get<GameListPage>('/api/client/games/', { params: { name } })
      .pipe(map((response) => response.games[0] ?? null));
  }

  /**
   * @brief Erstellt ein Spiel; Punktelimit und Armee waehlt man danach in der Lobby.
   *
   * @param name Name des Spiels, ueber den andere beitreten.
   * @param password Lobby-Passwort.
   * @return Das neue Spiel; 400 bei vergebenem Namen, 409, wenn man schon spielt oder kein Server frei ist.
   */
  createGame(name: string, password: string): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/game/', { name, password });
  }

  /**
   * @brief Tritt einem offenen Spiel bei; die Armee waehlt man danach in der Lobby.
   *
   * @param name Name des Spiels.
   * @param password Lobby-Passwort.
   * @return Das Spiel; 403 bei falschem Passwort, 409, wenn es voll ist oder man schon spielt.
   */
  joinGame(name: string, password: string): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/game/join/', { name, password });
  }

  /**
   * @brief Waehlt in der Lobby die eigene Armee (lobby_views.py, GameArmyView).
   *
   * @param armyId Eine eigene Armee, die hoechstens das Punktelimit kostet.
   * @return Das geaenderte Spiel; 400, wenn die Armee nicht passt, 409 ausserhalb der Lobby.
   */
  chooseArmy(armyId: number): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/game/army/', { army_id: armyId });
  }

  /**
   * @brief Waehlt in der Lobby als Host das Punktelimit (lobby_views.py, GamePointsView).
   *
   * @param pointsLimit Einer der Werte aus POINTS_OPTIONS.
   * @return Das geaenderte Spiel; 403 fuer den Gast, 409 ausserhalb der Lobby.
   */
  choosePoints(pointsLimit: number): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/game/points/', { points_limit: pointsLimit });
  }

  /** Das laufende Spiel des angemeldeten Nutzers, oder `null` wenn er gerade keins hat. */
  getCurrentGame(): Observable<{ game: GameDetail | null }> {
    return this.http.get<{ game: GameDetail | null }>('/api/client/game/current/');
  }

  /**
   * Startet das eigene Spiel aus der Lobby heraus -- nur als Host und erst mit
   * zweitem Spieler (siehe radish/backend/api/interfaces/player/views/client_views.py, GameStartView).
   * Synchron: die Antwort kommt erst, wenn die Spielinstanz das Spiel aufgesetzt
   * hat, und liefert es dann schon als "running". "mapName" ist der Name der Karte
   * (aus getMapNames); das Backend prüft sie und gibt sie der Spielinstanz, die
   * darauf spielt.
   */
  startGame(mapName: string): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/game/start/', { map: mapName });
  }

  /** Die Namen aller Karten für die Auswahl beim Spielstart, alphabetisch (api/client/maps/). */
  getMapNames(): Observable<string[]> {
    return this.http.get<{ maps: string[] }>('/api/client/maps/').pipe(map((response) => response.maps));
  }

  /** Verlaesst das aktuelle Spiel, siehe radish/backend/api/interfaces/player/views/client_views.py, LeaveGameView. */
  leaveGame(): Observable<{ status: string }> {
    return this.http.post<{ status: string }>('/api/client/game/leave/', {});
  }

  // --- Freunde, Einladungen, Chat ---------------------------------------------

  /**
   * @brief Sucht einen anderen Spieler (search_views.py).
   *
   * @param name Der ganze Name; Gross- und Kleinschreibung ist egal.
   * @return Der Spieler; 404, wenn es keinen gibt oder man es selbst ist.
   */
  findPlayer(name: string): Observable<PlayerIdentity> {
    return this.http.get<PlayerIdentity>('/api/client/players/', { params: { name } });
  }

  /** @brief Liefert Freunde, offene Anfragen und Ignorierte. */
  getFriends(): Observable<FriendLists> {
    return this.http.get<FriendLists>('/api/client/friends/');
  }

  /**
   * @brief Fragt eine Freundschaft an oder bestaetigt die Anfrage des anderen.
   *
   * @param identifier Kennung des anderen.
   * @return Ob daraus schon eine Freundschaft wurde; 403, wenn der andere einen ignoriert, 409 umgekehrt.
   */
  befriend(identifier: string): Observable<{ status: 'requested' | 'friends' }> {
    return this.http.post<{ status: 'requested' | 'friends' }>(friendUrl(identifier), {});
  }

  /**
   * @brief Loest eine Freundschaft, lehnt eine Anfrage ab oder zieht die eigene zurueck.
   *
   * @param identifier Kennung des anderen.
   * @return Endet ohne Wert, auch wenn es nichts zu loesen gab.
   */
  endFriendship(identifier: string): Observable<void> {
    return this.http.delete<void>(friendUrl(identifier));
  }

  /**
   * @brief Ignoriert einen Spieler; Freundschaft, Anfragen und Einladungen enden damit.
   *
   * @param identifier Kennung des anderen.
   * @return Endet ohne Wert.
   */
  ignorePlayer(identifier: string): Observable<void> {
    return this.http.post<void>(ignoredUrl(identifier), {});
  }

  /**
   * @brief Hebt das eigene Ignorieren auf.
   *
   * @param identifier Kennung des anderen.
   * @return Endet ohne Wert.
   */
  stopIgnoring(identifier: string): Observable<void> {
    return this.http.delete<void>(ignoredUrl(identifier));
  }

  /** @brief Liefert, wer den Spieler zu einem Spiel eingeladen hat, die neueste Einladung zuerst. */
  getInvitations(): Observable<PlayerIdentity[]> {
    return this.http
      .get<{ invitations: { from: PlayerIdentity }[] }>('/api/client/invitations/')
      .pipe(map((response) => response.invitations.map((invitation) => invitation.from)));
  }

  /**
   * @brief Eroeffnet eine Lobby und laedt einen Spieler dorthin ein.
   *
   * @param identifier Kennung des Eingeladenen.
   * @return Das neue Spiel; 403, wenn der andere einen ignoriert, 409, wenn man schon spielt oder kein Server frei ist.
   */
  invite(identifier: string): Observable<GameDetail> {
    return this.http.post<GameDetail>('/api/client/invitations/', { identifier });
  }

  /**
   * @brief Nimmt eine Einladung an.
   *
   * @param identifier Kennung des Einladenden.
   * @return Das Spiel, in dessen Lobby man jetzt ist; 404, wenn Einladung oder Lobby weg sind, 409, wenn man schon spielt.
   */
  acceptInvitation(identifier: string): Observable<GameDetail> {
    return this.http.post<GameDetail>(`${invitationUrl(identifier)}accept/`, {});
  }

  /**
   * @brief Lehnt eine Einladung ab.
   *
   * @param identifier Kennung des Einladenden.
   * @return Endet ohne Wert; 404, wenn es die Einladung nicht mehr gibt.
   */
  declineInvitation(identifier: string): Observable<void> {
    return this.http.delete<void>(invitationUrl(identifier));
  }

  /** @brief Liefert, von wem Nachrichten warten; wer zuletzt geschrieben hat, steht zuerst. */
  getChats(): Observable<Chat[]> {
    return this.http.get<{ chats: Chat[] }>('/api/client/chats/').pipe(map((response) => response.chats));
  }

  /**
   * @brief Liefert, was von einem Spieler wartet; es wartet weiter, bis confirmMessages es bestaetigt.
   *
   * @param identifier Kennung des Absenders.
   * @return Die Nachrichten, die aelteste zuerst; eigene sind nicht dabei.
   */
  getMessages(identifier: string): Observable<ChatMessage[]> {
    return this.http
      .get<{ messages: ChatMessage[] }>(chatUrl(identifier))
      .pipe(map((response) => response.messages));
  }

  /**
   * @brief Bestaetigt den Empfang von Nachrichten; das Backend loescht sie damit.
   *
   * @param identifier Kennung des Absenders.
   * @param ids Die Ids der empfangenen Nachrichten, mindestens eine; schon geloeschte schaden nicht.
   */
  confirmMessages(identifier: string, ids: number[]): Observable<void> {
    return this.http.post<void>(`${chatUrl(identifier)}received/`, { ids });
  }

  /**
   * @brief Sendet eine Nachricht.
   *
   * @param identifier Kennung des Empfaengers.
   * @param text Hoechstens CHAT_TEXT_MAX_LENGTH Zeichen, nicht nur Leerzeichen.
   * @return Die gespeicherte Nachricht, die das Backend dem Absender nur hier liefert; 403, wenn der andere
   *         einen ignoriert, 409 umgekehrt oder wenn auf ihn schon zu viele Nachrichten warten.
   */
  sendMessage(identifier: string, text: string): Observable<ChatMessage> {
    return this.http.post<ChatMessage>(chatUrl(identifier), { text });
  }

  /** @brief Loescht alle Nachrichten aller Spieler; braucht die Rolle "Radish-Admin" (admin_chat_views.py). */
  deleteAllChats(): Observable<void> {
    return this.http.delete<void>('/api/admin/chats/');
  }

  /**
   * @brief Liefert eine Seite der veroeffentlichten News; geht auch ohne Anmeldung (interfaces/news/views/public_views.py).
   *
   * @param page Die gewuenschte Seite ab 1.
   * @return Die Seite, oder die letzte vorhandene, wenn es die gewuenschte nicht gibt; leer ohne Eintraege.
   */
  listNews(page: number): Observable<NewsPage> {
    return this.http.get<NewsPage>('/api/public/news/', { params: { page } });
  }

  /**
   * @brief Liefert eine Seite aller News, auch der geplanten; braucht die Rolle "Radish-Admin"
   *        (interfaces/news/views/admin_views.py).
   *
   * @param page Die gewuenschte Seite ab 1.
   * @return Die Seite wie bei listNews; geplante Eintraege stehen zuerst.
   */
  listAllNews(page: number): Observable<NewsPage> {
    return this.http.get<NewsPage>('/api/admin/news/', { params: { page } });
  }

  /**
   * @brief Legt einen News-Eintrag an; braucht wie Aendern und Loeschen die Rolle "Radish-Admin"
   *        (interfaces/news/views/admin_views.py).
   *
   * @param input Titel und Text, beide nicht leer, und das Veroeffentlichungsdatum.
   * @return Der gespeicherte Eintrag; 400 je Feld, wenn eine Eingabe leer, zu lang oder ungueltig ist.
   */
  createNews(input: NewsInput): Observable<NewsEntry> {
    return this.http.post<NewsEntry>('/api/admin/news/', input);
  }

  /**
   * @brief Ersetzt Titel, Text und Veroeffentlichungsdatum eines News-Eintrags.
   *
   * @param id Id des Eintrags.
   * @param input Wie beim Anlegen.
   * @return Der geaenderte Eintrag; 400 je Feld wie beim Anlegen, 404, wenn es ihn nicht mehr gibt.
   */
  updateNews(id: number, input: NewsInput): Observable<NewsEntry> {
    return this.http.put<NewsEntry>(`/api/admin/news/${id}/`, input);
  }

  /**
   * @brief Loescht einen News-Eintrag.
   *
   * @param id Id des Eintrags.
   * @return Nichts; 404, wenn es den Eintrag nicht mehr gibt.
   */
  deleteNews(id: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/news/${id}/`);
  }

  /** @brief Liefert alle Topics des Forums, nach Namen (interfaces/forum/views/topic_views.py). */
  listForumTopics(): Observable<ForumTopic[]> {
    return this.http.get<{ topics: ForumTopic[] }>('/api/forum/topics/').pipe(map(({ topics }) => topics));
  }

  /** @brief Liefert ein Topic; 404, wenn es das nicht gibt. */
  getForumTopic(id: number): Observable<ForumTopic> {
    return this.http.get<ForumTopic>(`/api/forum/topics/${id}/`);
  }

  /**
   * @brief Legt ein Topic an; braucht wie Aendern und Loeschen die Rolle "Admin-Forum"
   *        (interfaces/forum/views/admin_views.py).
   *
   * @param input Name und Beschreibung, beide nicht leer.
   * @return Das gespeicherte Topic; 400 je Feld, 409 am Feld name, wenn er vergeben ist.
   */
  createForumTopic(input: ForumTopicInput): Observable<ForumTopic> {
    return this.http.post<ForumTopic>('/api/forum/admin/topics/', input);
  }

  /** @brief Ersetzt Name und Beschreibung eines Topics; Fehler wie beim Anlegen, 404, wenn es das nicht mehr gibt. */
  updateForumTopic(id: number, input: ForumTopicInput): Observable<ForumTopic> {
    return this.http.put<ForumTopic>(`/api/forum/admin/topics/${id}/`, input);
  }

  /** @brief Loescht ein Topic samt allen Threads und Posts. */
  deleteForumTopic(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/admin/topics/${id}/`);
  }

  /** @brief Liefert alle Regeln des Forums, nach ihrer Nummer (interfaces/forum/views/rule_views.py). */
  listForumRules(): Observable<ForumNumberedEntry[]> {
    return this.http.get<{ rules: ForumNumberedEntry[] }>('/api/forum/rules/').pipe(map(({ rules }) => rules));
  }

  /**
   * @brief Legt eine Regel an; braucht wie Aendern und Loeschen die Rolle "Admin-Forum"
   *        (interfaces/forum/views/admin_views.py).
   *
   * @param input Nummer ab 1, Name und Beschreibung, beide nicht leer.
   * @return Die gespeicherte Regel; 400 je Feld, 409 am Feld number oder name, wenn es vergeben ist.
   */
  createForumRule(input: ForumNumberedEntryInput): Observable<ForumNumberedEntry> {
    return this.http.post<ForumNumberedEntry>('/api/forum/admin/rules/', input);
  }

  /** @brief Ersetzt Nummer, Name und Beschreibung; Fehler wie beim Anlegen, 404, wenn es die Regel nicht mehr gibt. */
  updateForumRule(id: number, input: ForumNumberedEntryInput): Observable<ForumNumberedEntry> {
    return this.http.put<ForumNumberedEntry>(`/api/forum/admin/rules/${id}/`, input);
  }

  /** @brief Loescht eine Regel; die anderen behalten ihre Nummer. */
  deleteForumRule(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/admin/rules/${id}/`);
  }

  /** @brief Liefert alle Konsequenzen des Forums, nach ihrer Nummer (interfaces/forum/views/rule_views.py). */
  listForumConsequences(): Observable<ForumNumberedEntry[]> {
    return this.http
      .get<{ consequences: ForumNumberedEntry[] }>('/api/forum/consequences/')
      .pipe(map(({ consequences }) => consequences));
  }

  /** @brief Legt eine Konsequenz an; Rolle, Eingabe und Fehler wie bei createForumRule. */
  createForumConsequence(input: ForumNumberedEntryInput): Observable<ForumNumberedEntry> {
    return this.http.post<ForumNumberedEntry>('/api/forum/admin/consequences/', input);
  }

  /** @brief Ersetzt Nummer, Name und Beschreibung einer Konsequenz; Fehler wie bei updateForumRule. */
  updateForumConsequence(id: number, input: ForumNumberedEntryInput): Observable<ForumNumberedEntry> {
    return this.http.put<ForumNumberedEntry>(`/api/forum/admin/consequences/${id}/`, input);
  }

  /** @brief Loescht eine Konsequenz; die anderen behalten ihre Nummer. */
  deleteForumConsequence(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/admin/consequences/${id}/`);
  }

  /** @brief Liefert den Text oben auf der Regelseite (interfaces/forum/views/rule_views.py). */
  getForumRulesIntro(): Observable<ForumRulesIntro> {
    return this.http.get<ForumRulesIntro>('/api/forum/rules/intro/');
  }

  /** @brief Ersetzt den Text der Regelseite, leer nimmt ihn zurueck; braucht die Rolle "Admin-Forum". */
  updateForumRulesIntro(input: ForumRulesIntro): Observable<ForumRulesIntro> {
    return this.http.put<ForumRulesIntro>('/api/forum/admin/rules/intro/', input);
  }

  /**
   * @brief Liefert eine Seite der Threads eines Topics, der neueste zuerst (interfaces/forum/views/thread_views.py).
   *
   * @param topicId Id des Topics.
   * @param closed true liefert nur geschlossene Threads, false nur offene.
   * @param page Die gewuenschte Seite ab 1.
   * @return Die Seite, oder die letzte vorhandene, wenn es die gewuenschte nicht gibt; 404 ohne das Topic.
   */
  listForumThreads(topicId: number, closed: boolean, page: number): Observable<ForumThreadPage> {
    const params: Record<string, number> = closed ? { page, closed: 1 } : { page };
    return this.http.get<ForumThreadPage>(`/api/forum/topics/${topicId}/threads/`, { params });
  }

  /**
   * @brief Liefert die drei neuesten offenen Threads aus allen Topics samt Inhalt, der neueste zuerst
   *        (interfaces/forum/views/thread_views.py, NewestThreadsView).
   *
   * @return Hoechstens drei Threads, leer ohne offene; 403 ohne Zugang zum Forum (AuthService.canUseForum).
   */
  listNewestForumThreads(): Observable<ForumThread[]> {
    return this.http.get<{ threads: ForumThread[] }>('/api/forum/threads/newest/').pipe(map(({ threads }) => threads));
  }

  /** @brief Liefert einen Thread samt Inhalt, ohne seine Posts; 404, wenn es ihn nicht gibt. */
  getForumThread(id: number): Observable<ForumThread> {
    return this.http.get<ForumThread>(`/api/forum/threads/${id}/`);
  }

  /** @brief Legt einen Thread an und liefert ihn; 400 je Feld, 404, wenn es das Topic nicht mehr gibt. */
  createForumThread(topicId: number, input: ForumThreadInput): Observable<ForumThread> {
    return this.http.post<ForumThread>(`/api/forum/topics/${topicId}/threads/`, input);
  }

  /** @brief Ersetzt die Texte eines eigenen Threads; 403, wenn er fremd ist, 409, wenn er geschlossen ist. */
  updateForumThread(id: number, input: ForumThreadInput): Observable<ForumThread> {
    return this.http.put<ForumThread>(`/api/forum/threads/${id}/`, input);
  }

  /** @brief Loescht einen eigenen Thread samt allen Posts; 403, wenn er fremd ist, 409, wenn er geschlossen ist. */
  deleteForumThread(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/threads/${id}/`);
  }

  /** @brief Loescht einen beliebigen Thread samt allen Posts; braucht die Rolle "Admin-Forum". */
  deleteForumThreadAsAdmin(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/admin/threads/${id}/`);
  }

  /** @brief Schliesst einen Thread oder oeffnet ihn wieder und liefert ihn; braucht die Rolle "Admin-Forum". */
  setForumThreadClosed(id: number, closed: boolean): Observable<ForumThread> {
    return this.http.put<ForumThread>(`/api/forum/admin/threads/${id}/closed/`, { closed });
  }

  /** @brief Verschiebt einen Thread samt Posts in ein anderes Topic und liefert ihn; braucht "Admin-Forum". */
  moveForumThread(id: number, topicId: number): Observable<ForumThread> {
    return this.http.put<ForumThread>(`/api/forum/admin/threads/${id}/topic/`, { topic_id: topicId });
  }

  /**
   * @brief Liefert eine Seite der Posts eines Threads, der aelteste zuerst (interfaces/forum/views/post_views.py).
   *
   * @param threadId Id des Threads.
   * @param page Die gewuenschte Seite ab 1.
   * @return Die Seite, oder die letzte vorhandene, wenn es die gewuenschte nicht gibt; 404 ohne den Thread.
   */
  listForumPosts(threadId: number, page: number): Observable<ForumPostPage> {
    return this.http.get<ForumPostPage>(`/api/forum/threads/${threadId}/posts/`, { params: { page } });
  }

  /** @brief Schreibt einen Post und liefert ihn; 400 am Feld content, 409, wenn der Thread geschlossen ist. */
  createForumPost(threadId: number, input: ForumPostInput): Observable<ForumPost> {
    return this.http.post<ForumPost>(`/api/forum/threads/${threadId}/posts/`, input);
  }

  /** @brief Ersetzt den Text eines eigenen Posts; 403, wenn er fremd ist, 409, wenn der Thread geschlossen ist. */
  updateForumPost(id: number, input: ForumPostInput): Observable<ForumPost> {
    return this.http.put<ForumPost>(`/api/forum/posts/${id}/`, input);
  }

  /** @brief Loescht einen eigenen Post; 403, wenn er fremd ist, 409, wenn der Thread geschlossen ist. */
  deleteForumPost(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/posts/${id}/`);
  }

  /** @brief Loescht einen beliebigen Post; braucht die Rolle "Admin-Forum". */
  deleteForumPostAsAdmin(id: number): Observable<void> {
    return this.http.delete<void>(`/api/forum/admin/posts/${id}/`);
  }

  /**
   * @brief Haengt ein Bild an einen eigenen Post (interfaces/forum/views/attachment_views.py).
   *
   * @param postId Id des Posts.
   * @param file Eine PNG in den Grenzen von FORUM_ATTACHMENTS; ihr Name wird nicht gespeichert.
   * @return Die Id des Bilds; 400 am Feld file, 403, wenn der Post fremd ist, 409, wenn der Thread geschlossen ist
   *         oder der Post schon genug Bilder hat, 429 nach zu vielen Bildern in kurzer Zeit.
   */
  uploadForumAttachment(postId: number, file: File): Observable<{ id: string }> {
    const form = new FormData();
    form.append('file', file);
    return this.http.post<{ id: string }>(`/api/forum/posts/${postId}/attachments/`, form);
  }

  /** @brief Laedt ein Bild eines Posts, eine PNG; ueber den Client mit Token, denn ein <img src> schickt keinen mit. */
  forumAttachmentBlob(id: string): Observable<Blob> {
    return this.http.get(`/api/forum/attachments/${id}/`, { responseType: 'blob' });
  }

  /** @brief Entfernt ein Bild vom eigenen Post; 403, wenn er fremd ist, 409, wenn der Thread geschlossen ist. */
  deleteForumAttachment(id: string): Observable<void> {
    return this.http.delete<void>(`/api/forum/attachments/${id}/`);
  }

  /** @brief Liefert alle Fraktionen des Armeekatalogs, nach Namen (interfaces/fraktionen/views/faction_views.py). */
  listFactions(): Observable<FactionEntry[]> {
    return this.http.get<{ factions: FactionEntry[] }>('/api/fraktionen/factions/').pipe(map(({ factions }) => factions));
  }

  /** @brief Liefert eine Fraktion mit Text und Arsenal; 404, wenn der Armeekatalog den Namen nicht kennt. */
  getFaction(name: string): Observable<FactionPage> {
    return this.http.get<FactionPage>(`/api/fraktionen/factions/${encodeURIComponent(name)}/`);
  }

  /** @brief Laedt ein Banner oder ein Bild des Arsenals, eine PNG (interfaces/fraktionen/views/image_views.py). */
  factionImageBlob(id: string): Observable<Blob> {
    return this.http.get(`/api/fraktionen/images/${id}/`, { responseType: 'blob' });
  }

  /**
   * @brief Liefert die Artikel aller Fraktionen, auch die ohne Eintrag im Armeekatalog; braucht wie alles Pflegen die
   *        Rolle "Admin-Fluff" (interfaces/fraktionen/views/admin_views.py).
   */
  listFactionArticles(): Observable<FactionArticle[]> {
    return this.http
      .get<{ articles: FactionArticle[] }>('/api/fraktionen/admin/articles/')
      .pipe(map(({ articles }) => articles));
  }

  /** @brief Legt einen Artikel ohne Bild an; 400 je Feld, 409, wenn es zu dem Namen schon einen gibt. */
  createFactionArticle(input: FactionArticleInput): Observable<FactionArticle> {
    return this.http.post<FactionArticle>('/api/fraktionen/admin/articles/', input);
  }

  /** @brief Ersetzt alles ausser dem Bild; Fehler wie bei createFactionArticle, dazu 404. */
  updateFactionArticle(id: number, input: FactionArticleInput): Observable<FactionArticle> {
    return this.http.put<FactionArticle>(`/api/fraktionen/admin/articles/${id}/`, input);
  }

  /** @brief Loescht einen Artikel samt seinem Bild, endgueltig. */
  deleteFactionArticle(id: number): Observable<void> {
    return this.http.delete<void>(`/api/fraktionen/admin/articles/${id}/`);
  }

  /**
   * @brief Setzt oder ersetzt das Bild eines Artikels, bei einer Fraktion ihr Banner.
   *
   * @param id Id des Artikels.
   * @param file Eine PNG in den Grenzen von FACTION_ARTICLE_LIMITS; ihr Name wird nicht gespeichert.
   * @return Der Artikel mit neuer image_id; 400 am Feld file, 503, wenn gerade zu viele Bilder verarbeitet werden.
   */
  uploadFactionArticleImage(id: number, file: File): Observable<FactionArticle> {
    const form = new FormData();
    form.append('file', file);
    return this.http.put<FactionArticle>(`/api/fraktionen/admin/articles/${id}/image/`, form);
  }

  /** @brief Entfernt das Bild eines Artikels; sein Text bleibt. */
  deleteFactionArticleImage(id: number): Observable<void> {
    return this.http.delete<void>(`/api/fraktionen/admin/articles/${id}/image/`);
  }

  /**
   * @brief Liefert das Impressum; geht auch ohne Anmeldung (interfaces/impressum/views/public_views.py).
   *
   * @return Alle Werte.
   */
  getImpressum(): Observable<Impressum> {
    return this.http.get<Impressum>('/api/public/impressum/');
  }

  /**
   * @brief Aendert Werte des Impressums; braucht die Rolle "Radish-Admin" (interfaces/impressum/views/admin_views.py).
   *
   * @param values Nur die Werte, die sich aendern sollen; ein leerer String leert den Wert.
   * @return Alle Werte nach dem Speichern; schlaegt mit 400 je Feld fehl, wenn einer ungueltig ist.
   */
  updateImpressum(values: Partial<Impressum>): Observable<Impressum> {
    return this.http.patch<Impressum>('/api/admin/impressum/', values);
  }

  /**
   * @brief Liefert die Werte der Datenschutzseite; geht auch ohne Anmeldung (interfaces/datenschutz/views/public_views.py).
   *
   * @return Alle Werte.
   */
  getDatenschutz(): Observable<Datenschutz> {
    return this.http.get<Datenschutz>('/api/public/datenschutz/');
  }

  /**
   * @brief Aendert Werte der Datenschutzseite; braucht die Rolle "Radish-Admin"
   *        (interfaces/datenschutz/views/admin_views.py).
   *
   * @param values Nur die Werte, die sich aendern sollen; ein leerer String leert den Wert.
   * @return Alle Werte nach dem Speichern; schlaegt mit 400 je Feld fehl, wenn einer ungueltig ist.
   */
  updateDatenschutz(values: Partial<Datenschutz>): Observable<Datenschutz> {
    return this.http.patch<Datenschutz>('/api/admin/datenschutz/', values);
  }

  /**
   * @brief Liefert alle Lizenzen; geht auch ohne Anmeldung (interfaces/lizenzen/views/public_views.py).
   *
   * @return Die Lizenzen in der Reihenfolge, in der sie hinzugefuegt wurden.
   */
  listLicenses(): Observable<License[]> {
    return this.http.get<License[]>('/api/public/lizenzen/');
  }

  /**
   * @brief Fuegt eine Lizenz hinzu; braucht wie Entfernen die Rolle "Radish-Admin" (interfaces/lizenzen/views/admin_views.py).
   *
   * @param input Die Angaben zur Lizenz.
   * @return Die gespeicherte Lizenz; schlaegt mit 400 je Feld fehl, wenn eine Angabe ungueltig ist.
   */
  addLicense(input: LicenseInput): Observable<License> {
    return this.http.post<License>('/api/admin/lizenzen/', input);
  }

  /**
   * @brief Entfernt eine Lizenz.
   *
   * @param id Id der Lizenz.
   * @return Meldet nur den Erfolg; schlaegt mit 404 fehl, wenn es sie nicht mehr gibt.
   */
  removeLicense(id: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/lizenzen/${id}/`);
  }

  /**
   * @brief Liefert alle Beitraege von "Radish sucht"; geht auch ohne Anmeldung (wanted_views.py).
   *
   * @return Die Beitraege, der neueste zuerst; leer, wenn es keine gibt.
   */
  listWantedPosts(): Observable<WantedPost[]> {
    return this.http.get<{ posts: WantedPost[] }>('/api/public/wanted/').pipe(map((response) => response.posts));
  }

  /**
   * @brief Legt einen Beitrag an; braucht wie Aendern und Loeschen die Rolle "Radish-Admin" (admin_wanted_views.py).
   *
   * @param input Titel und Text, beide nicht leer.
   * @return Der gespeicherte Beitrag; 400 je Feld, wenn eine Eingabe leer oder zu lang ist.
   */
  createWantedPost(input: PostInput): Observable<WantedPost> {
    return this.http.post<WantedPost>('/api/admin/wanted/', input);
  }

  /**
   * @brief Ersetzt Titel und Text eines Beitrags.
   *
   * @param id Id des Beitrags.
   * @param input Titel und Text, beide nicht leer.
   * @return Der geaenderte Beitrag; 400 je Feld wie beim Anlegen, 404, wenn es ihn nicht mehr gibt.
   */
  updateWantedPost(id: number, input: PostInput): Observable<WantedPost> {
    return this.http.put<WantedPost>(`/api/admin/wanted/${id}/`, input);
  }

  /**
   * @brief Loescht einen Beitrag.
   *
   * @param id Id des Beitrags.
   * @return Nichts; 404, wenn es den Beitrag nicht mehr gibt.
   */
  deleteWantedPost(id: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/wanted/${id}/`);
  }

  /**
   * Alle aktuell angemeldeten Game-Server (Adminbereich, siehe
   * radish/backend/api/interfaces/admin/views/admin_views.py, AdminServerListView -- erfordert die
   * Keycloak-Realm-Rolle "Radish-Admin").
   */
  listServers(): Observable<{ servers: GameServerEntry[] }> {
    return this.http.get<{ servers: GameServerEntry[] }>('/api/admin/servers/');
  }

  getCatalog(): Observable<{ species: SpeciesCatalog[] }> {
    return this.http.get<{ species: SpeciesCatalog[] }>('/api/client/catalog/');
  }

  listArmies(): Observable<{ armies: ArmyListEntry[] }> {
    return this.http.get<{ armies: ArmyListEntry[] }>('/api/client/armies/');
  }

  getArmy(id: number): Observable<ArmyDetail> {
    return this.http.get<ArmyDetail>(`/api/client/armies/${id}/`);
  }

  createArmy(army: ArmyInput): Observable<ArmyDetail> {
    return this.http.post<ArmyDetail>('/api/client/armies/', army);
  }

  updateArmy(id: number, army: ArmyInput): Observable<ArmyDetail> {
    return this.http.put<ArmyDetail>(`/api/client/armies/${id}/`, army);
  }

  deleteArmy(id: number): Observable<void> {
    return this.http.delete<void>(`/api/client/armies/${id}/`);
  }

  /** Eintraege einer Katalog-Ressource, optional gefiltert (siehe CatalogFilter). */
  listCatalogEntries<T>(resource: CatalogResource, filter: CatalogFilter = {}): Observable<T[]> {
    const params: Record<string, string | number> = {};
    for (const [key, value] of Object.entries(filter)) {
      if (value !== undefined && value !== '') {
        params[key] = value;
      }
    }
    return this.http
      .get<Record<string, T[]>>(`${CATALOG_URL}/${resource}/`, { params })
      .pipe(map((response) => response[CATALOG_LIST_KEYS[resource]]));
  }

  getCatalogEntry<T>(resource: CatalogResource, id: number): Observable<T> {
    return this.http.get<T>(`${CATALOG_URL}/${resource}/${id}/`);
  }

  createCatalogEntry<T>(resource: CatalogResource, entry: object): Observable<T> {
    return this.http.post<T>(`${CATALOG_URL}/${resource}/`, entry);
  }

  updateCatalogEntry<T>(resource: CatalogResource, id: number, entry: object): Observable<T> {
    return this.http.put<T>(`${CATALOG_URL}/${resource}/${id}/`, entry);
  }

  /** Aendert nur die genannten Felder (PATCH), etwa das Bild eines Einheitentyps. */
  patchCatalogEntry<T>(resource: CatalogResource, id: number, fields: object): Observable<T> {
    return this.http.patch<T>(`${CATALOG_URL}/${resource}/${id}/`, fields);
  }

  /**
   * @brief Sagt vorher, was deleteCatalogEntry bewirkt.
   *
   * @param resource Die Art des Eintrags.
   * @param id Die Id des Eintrags.
   * @return Der Stand von jetzt; 404, wenn es den Eintrag nicht mehr gibt.
   */
  getRemovalImpact(resource: CatalogResource, id: number): Observable<RemovalImpact> {
    return this.http.get<RemovalImpact>(`${CATALOG_URL}/${resource}/${id}/removal-impact/`);
  }

  /**
   * @brief Loescht einen Katalogeintrag samt allem, was in Armeen auf ihn verweist.
   *
   * @param resource Die Art des Eintrags.
   * @param id Die Id des Eintrags.
   * @return Nichts; 409, wenn eine Armee der Spezies in einem Spiel steckt oder jemand gerade eine Armee
   *         mit dem Eintrag gespeichert hat.
   */
  deleteCatalogEntry(resource: CatalogResource, id: number): Observable<void> {
    return this.http.delete<void>(`${CATALOG_URL}/${resource}/${id}/`);
  }

  /** Alle Tile-Typen mit ihren Werten, in der Reihenfolge des Spiels. */
  listTerrainTypes(): Observable<AdminTerrainType[]> {
    return this.http
      .get<{ terrain: AdminTerrainType[] }>('/api/admin/terrain/')
      .pipe(map((response) => response.terrain));
  }

  getTerrainType(code: string): Observable<AdminTerrainType> {
    return this.http.get<AdminTerrainType>(`/api/admin/terrain/${code}/`);
  }

  updateTerrainType(code: string, values: AdminTerrainValues): Observable<AdminTerrainType> {
    return this.http.put<AdminTerrainType>(`/api/admin/terrain/${code}/`, values);
  }

  // --- Tile-Bilder ------------------------------------------------------------

  /** Laedt eine PNG zu einem Tile-Typ hoch; der Name ist der Dateiname, klein geschrieben. */
  uploadTerrainImage(code: string, file: File): Observable<AdminTerrainType> {
    const form = new FormData();
    form.append('file', file);
    return this.http.post<AdminTerrainType>(`/api/admin/terrain/${code}/images/`, form);
  }

  /** Ersetzt den Inhalt einer PNG eines Tile-Typs; ihr Name bleibt. */
  replaceTerrainImage(code: string, imageId: number, file: File): Observable<AdminTerrainType> {
    const form = new FormData();
    form.append('file', file);
    return this.http.put<AdminTerrainType>(`/api/admin/terrain/${code}/images/${imageId}/`, form);
  }

  deleteTerrainImage(code: string, imageId: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/terrain/${code}/images/${imageId}/`);
  }

  /** Die Bytes einer PNG eines Tile-Typs fuer die Vorschau (siehe spriteImageBlob). */
  terrainImageBlob(code: string, imageId: number): Observable<Blob> {
    return this.http.get(`/api/admin/terrain/${code}/images/${imageId}/file/`, { responseType: 'blob' });
  }

  /** Setzt Bild und Dekorationen eines Tile-Typs; was fehlt, gibt es danach nicht mehr. */
  setTerrainLook(code: string, look: AdminTerrainLook): Observable<AdminTerrainType> {
    return this.http.put<AdminTerrainType>(`/api/admin/terrain/${code}/look/`, look);
  }

  /** Die Namen aller Karten, alphabetisch. */
  listMaps(): Observable<string[]> {
    return this.http.get<{ maps: string[] }>('/api/admin/maps/').pipe(map((response) => response.maps));
  }

  getMap(name: string): Observable<AdminMap> {
    return this.http.get<AdminMap>(mapUrl(name));
  }

  createMap(input: AdminMapInput): Observable<AdminMap> {
    return this.http.post<AdminMap>('/api/admin/maps/', input);
  }

  /** Ersetzt die Karte "name" ganz -- auch ihren Namen, wenn input einen anderen nennt. */
  updateMap(name: string, input: AdminMapInput): Observable<AdminMap> {
    return this.http.put<AdminMap>(mapUrl(name), input);
  }

  deleteMap(name: string): Observable<void> {
    return this.http.delete<void>(mapUrl(name));
  }

  // --- Einheitenbilder -------------------------------------------------------

  listSprites(): Observable<AdminSprite[]> {
    return this.http
      .get<{ sprites: AdminSprite[] }>('/api/admin/sprites/')
      .pipe(map((response) => response.sprites));
  }

  getSprite(id: number): Observable<AdminSprite> {
    return this.http.get<AdminSprite>(`/api/admin/sprites/${id}/`);
  }

  createSprite(key: string): Observable<AdminSprite> {
    return this.http.post<AdminSprite>('/api/admin/sprites/', { key });
  }

  updateSprite(id: number, values: Partial<AdminSpriteValues>): Observable<AdminSprite> {
    return this.http.patch<AdminSprite>(`/api/admin/sprites/${id}/`, values);
  }

  deleteSprite(id: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/sprites/${id}/`);
  }

  /** Laedt eine PNG hoch; ohne "name" gilt der Dateiname, klein geschrieben. */
  uploadSpriteImage(id: number, file: File, name?: string): Observable<AdminSprite> {
    const form = new FormData();
    form.append('file', file);
    if (name) {
      form.append('name', name);
    }
    return this.http.post<AdminSprite>(`/api/admin/sprites/${id}/images/`, form);
  }

  /** Ersetzt den Inhalt einer PNG; ihr Name bleibt. */
  replaceSpriteImage(id: number, imageId: number, file: File): Observable<AdminSprite> {
    const form = new FormData();
    form.append('file', file);
    return this.http.put<AdminSprite>(`/api/admin/sprites/${id}/images/${imageId}/`, form);
  }

  deleteSpriteImage(id: number, imageId: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/sprites/${id}/images/${imageId}/`);
  }

  /**
   * Die Bytes einer PNG fuer die Vorschau -- ueber den Client mit Token, denn
   * ein <img src> schickt keinen mit.
   */
  spriteImageBlob(id: number, imageId: number): Observable<Blob> {
    return this.http.get(`/api/admin/sprites/${id}/images/${imageId}/file/`, { responseType: 'blob' });
  }

  /** Setzt alle Atlanten auf einmal; was fehlt, gibt es danach nicht mehr. */
  putSpriteAtlases(id: number, atlases: AdminSpriteAtlas[]): Observable<AdminSprite> {
    return this.http.put<AdminSprite>(`/api/admin/sprites/${id}/atlases/`, atlases);
  }

  // --- Effekte ---------------------------------------------------------------

  listEffects(): Observable<AdminEffect[]> {
    return this.http
      .get<{ effects: AdminEffect[] }>('/api/admin/effects/')
      .pipe(map((response) => response.effects));
  }

  getEffect(id: number): Observable<AdminEffect> {
    return this.http.get<AdminEffect>(`/api/admin/effects/${id}/`);
  }

  createEffect(key: string, values: AdminEffectValues): Observable<AdminEffect> {
    return this.http.post<AdminEffect>('/api/admin/effects/', { key, ...values });
  }

  updateEffect(id: number, values: Partial<AdminEffectValues>): Observable<AdminEffect> {
    return this.http.patch<AdminEffect>(`/api/admin/effects/${id}/`, values);
  }

  deleteEffect(id: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/effects/${id}/`);
  }

  /** Laedt eine PNG hoch; ohne "name" gilt der Dateiname, klein geschrieben. */
  uploadEffectImage(id: number, file: File, name?: string): Observable<AdminEffect> {
    const form = new FormData();
    form.append('file', file);
    if (name) {
      form.append('name', name);
    }
    return this.http.post<AdminEffect>(`/api/admin/effects/${id}/images/`, form);
  }

  /** Ersetzt den Inhalt einer PNG; ihr Name bleibt. */
  replaceEffectImage(id: number, imageId: number, file: File): Observable<AdminEffect> {
    const form = new FormData();
    form.append('file', file);
    return this.http.put<AdminEffect>(`/api/admin/effects/${id}/images/${imageId}/`, form);
  }

  /** Loescht eine PNG; 409, solange ein Atlas sie zeigt. */
  deleteEffectImage(id: number, imageId: number): Observable<void> {
    return this.http.delete<void>(`/api/admin/effects/${id}/images/${imageId}/`);
  }

  /** Die Bytes einer PNG eines Effekts fuer die Vorschau (siehe spriteImageBlob). */
  effectImageBlob(id: number, imageId: number): Observable<Blob> {
    return this.http.get(`/api/admin/effects/${id}/images/${imageId}/file/`, { responseType: 'blob' });
  }

  /** Setzt alle Atlanten auf einmal; was fehlt, gibt es danach nicht mehr. */
  putEffectAtlases(id: number, atlases: AdminEffectAtlas[]): Observable<AdminEffect> {
    return this.http.put<AdminEffect>(`/api/admin/effects/${id}/atlases/`, atlases);
  }
}

/** Die URL einer Karte; ihr Name kann Leerzeichen, Umlaute und andere Zeichen enthalten. */
function mapUrl(name: string): string {
  return `/api/admin/maps/${encodeURIComponent(name)}/`;
}

function friendUrl(identifier: string): string {
  return `/api/client/friends/${encodeURIComponent(identifier)}/`;
}

function ignoredUrl(identifier: string): string {
  return `/api/client/ignored/${encodeURIComponent(identifier)}/`;
}

function invitationUrl(identifier: string): string {
  return `/api/client/invitations/${encodeURIComponent(identifier)}/`;
}

function chatUrl(identifier: string): string {
  return `/api/client/chats/${encodeURIComponent(identifier)}/`;
}
