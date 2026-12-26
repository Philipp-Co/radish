import { FORUM_MAX_LENGTH, ForumPostInput, ForumThreadInput, ForumTopicInput } from '../../../../core/api.service';
import { TextField } from '../../../../shared/text-form/text-form.component';

/** @brief Die Felder eines Topics im Formular. */
export const TOPIC_FIELDS: readonly TextField<keyof ForumTopicInput>[] = [
  { name: 'name', label: 'Name', maxLength: FORUM_MAX_LENGTH.topicName },
  { name: 'description', label: 'Beschreibung', maxLength: FORUM_MAX_LENGTH.topicDescription, rows: 4 },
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
