/** @brief So viele Eintraege haelt eine offene Karte hoechstens; aeltere zaehlen nur noch in omitted. */
export const MAX_EVENTS = 20;

/** @brief Was ein Spieler getan hat und wie oft. */
export interface NotificationEvent {
  /** Was geschah, z.B. "message"; die Werte stehen im Schema. */
  event: string;
  /** Nickname dessen, der es getan hat. */
  player: string;
  count: number;
}

/**
 * @brief Der ausgepackte payload eines Hinweises.
 *
 * Form: radish/backend/schema/notification-payload.schema.json.
 */
export interface NotificationSummary {
  /** Je Ereignis und Spieler ein Eintrag, das juengste zuerst. */
  events: NotificationEvent[];
  /** Zahl der Ereignisse, deren Eintraege weggelassen sind. */
  omitted: number;
}

/**
 * @brief Packt den payload eines Hinweises aus.
 *
 * Prueft nicht gegen das Schema; das tut das Backend beim Erzeugen.
 *
 * @param payload Der Text aus dem Hinweis.
 * @return Sein Inhalt; wirft einen SyntaxError, wenn der Text kein JSON ist.
 */
export function parseSummary(payload: string): NotificationSummary {
  return JSON.parse(payload) as NotificationSummary;
}

/**
 * @brief Fuehrt einen neuen Hinweis in den ein, der noch offen steht.
 *
 * Dieselbe Regel wie im Backend beim Ablegen (add_event in
 * radish/backend/api/domain/notifications/message.py): Dasselbe Ereignis desselben
 * Spielers zaehlt zusammen, das Neuere steht vorn.
 *
 * @param open Der offene Hinweis; wird nicht veraendert.
 * @param newer Der neue Hinweis desselben Absenders; wird nicht veraendert.
 * @return Beide zusammen, mit hoechstens MAX_EVENTS Eintraegen; kein Ereignis faellt aus der Zaehlung.
 */
export function mergeSummaries(open: NotificationSummary, newer: NotificationSummary): NotificationSummary {
  const repeated = newer.events.map((entry) => ({
    ...entry,
    count: entry.count + countEvents(open.events.filter((other) => isSameEvent(entry, other))),
  }));
  const untouched = open.events.filter((entry) => !newer.events.some((other) => isSameEvent(entry, other)));
  const events = [...repeated, ...untouched];
  return {
    events: events.slice(0, MAX_EVENTS),
    omitted: open.omitted + newer.omitted + countEvents(events.slice(MAX_EVENTS)),
  };
}

/**
 * @brief Zaehlt, fuer wie viele Ereignisse Eintraege stehen.
 *
 * @param entries Die Eintraege, auch keine.
 * @return Die Summe ihrer Anzahlen.
 */
export function countEvents(entries: readonly NotificationEvent[]): number {
  return entries.reduce((sum, entry) => sum + entry.count, 0);
}

function isSameEvent(entry: NotificationEvent, other: NotificationEvent): boolean {
  return entry.event === other.event && entry.player === other.player;
}
