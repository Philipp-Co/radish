import { WantedPost } from '../app/core/api.service';

/** Ein Beitrag von "Radish sucht"; Titel und Text nennen die Id. */
export function wantedPost(id: number, overrides: Partial<WantedPost> = {}): WantedPost {
  return { id, title: `Titel ${id}`, text: `Text ${id}`, created_at: '2026-12-24T10:15:00Z', ...overrides };
}
