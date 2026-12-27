import {
  FORUM_MAX_LENGTH,
  ForumNumberedEntryInput,
  ForumPostInput,
  ForumRulesIntro,
  ForumThreadInput,
  ForumTopicInput,
} from '../../../../core/api.service';
import { TextField } from '../../../../shared/text-form/text-form.component';

/** @brief Die Felder eines Topics im Formular. */
export const TOPIC_FIELDS: readonly TextField<keyof ForumTopicInput>[] = [
  { name: 'name', label: 'Name', maxLength: FORUM_MAX_LENGTH.topicName },
  { name: 'description', label: 'Beschreibung', maxLength: FORUM_MAX_LENGTH.topicDescription, rows: 4 },
];

/** @brief Die Textfelder einer Regel oder Konsequenz; die Nummer ergaenzt NumberedEntryFormComponent. */
export const ENTRY_FIELDS: readonly TextField<keyof Omit<ForumNumberedEntryInput, 'number'>>[] = [
  { name: 'name', label: 'Name', maxLength: FORUM_MAX_LENGTH.entryName },
  { name: 'description', label: 'Beschreibung', maxLength: FORUM_MAX_LENGTH.entryDescription, rows: 4 },
];

/** @brief Das eine Feld des Texts oben auf der Regelseite; leer nimmt es ihn zurueck. */
export const RULES_INTRO_FIELDS: readonly TextField<keyof ForumRulesIntro>[] = [
  { name: 'content', label: 'Text', maxLength: FORUM_MAX_LENGTH.rulesIntro, rows: 8, optional: true },
];

/** @brief Die Felder eines Threads im Formular. */
export const THREAD_FIELDS: readonly TextField<keyof ForumThreadInput>[] = [
  { name: 'title', label: 'Überschrift', maxLength: FORUM_MAX_LENGTH.threadTitle },
  { name: 'description', label: 'Beschreibung', maxLength: FORUM_MAX_LENGTH.threadDescription, rows: 2 },
  { name: 'content', label: 'Inhalt', maxLength: FORUM_MAX_LENGTH.threadContent, rows: 10 },
];

/** @brief Das eine Feld eines Posts im Formular. */
export const POST_FIELDS: readonly TextField<keyof ForumPostInput>[] = [
  { name: 'content', label: 'Text', maxLength: FORUM_MAX_LENGTH.postContent, rows: 6 },
];
