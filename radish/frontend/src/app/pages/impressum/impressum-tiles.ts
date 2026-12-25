import { Impressum } from '../../core/api.service';

/** @brief Ein Wert des Impressums auf der Seite. */
export interface ImpressumField {
  key: keyof Impressum;
  label: string;
  /** Ob Besucher die Bezeichnung vor dem Wert sehen; Admins sehen sie immer. */
  labelled: boolean;
}

/** @brief Eine Kachel des Impressums: Ueberschrift und Werte, in der Reihenfolge der Anzeige. */
export interface ImpressumTile {
  heading: string;
  fields: ImpressumField[];
}

/** @brief Alle Kacheln des Impressums; Ueberschriften und Felder stehen fest, die Werte pflegt ein Admin. */
export const IMPRESSUM_TILES: ImpressumTile[] = [
  {
    heading: 'Angaben gemäß § 5 DDG',
    fields: [
      { key: 'name', label: 'Name', labelled: false },
      { key: 'street', label: 'Straße und Hausnummer', labelled: false },
      { key: 'city', label: 'Postleitzahl und Ort', labelled: false },
    ],
  },
  { heading: 'Vertreten durch', fields: [{ key: 'represented_by', label: 'Name', labelled: false }] },
  {
    heading: 'Kontakt',
    fields: [
      { key: 'phone', label: 'Telefon', labelled: true },
      { key: 'email', label: 'E-Mail', labelled: true },
    ],
  },
  {
    heading: 'Registereintrag',
    fields: [
      { key: 'register_court', label: 'Registergericht', labelled: true },
      { key: 'register_number', label: 'Registernummer', labelled: true },
    ],
  },
  {
    heading: 'Umsatzsteuer-ID',
    fields: [{ key: 'vat_id', label: 'Umsatzsteuer-Identifikationsnummer gemäß § 27a UStG', labelled: true }],
  },
  {
    heading: 'Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV',
    fields: [
      { key: 'responsible_name', label: 'Name', labelled: false },
      { key: 'responsible_street', label: 'Straße und Hausnummer', labelled: false },
      { key: 'responsible_city', label: 'Postleitzahl und Ort', labelled: false },
    ],
  },
];
