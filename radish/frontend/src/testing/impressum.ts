import { Impressum } from '../app/core/api.service';

/**
 * @brief Baut ein Impressum, dessen Werte leer sind wie vor dem ersten Speichern.
 *
 * @param overrides Werte, die nicht leer sein sollen.
 * @return Das Impressum, wie es das Backend liefert.
 */
export function impressum(overrides: Partial<Impressum> = {}): Impressum {
  return {
    name: '',
    street: '',
    city: '',
    represented_by: '',
    phone: '',
    email: '',
    register_court: '',
    register_number: '',
    vat_id: '',
    responsible_name: '',
    responsible_street: '',
    responsible_city: '',
    ...overrides,
  };
}
