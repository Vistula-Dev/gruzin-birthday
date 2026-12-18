import catalog from './entries.json';

export type Entry = {
  /** Pełna data zdarzenia, które przypisuje wpis do kalendarza. */
  eventDate: string;
  originalTitle: string;
  sourceUrl: string;
  publicationDate: string;
  imageUrl?: string;
  imageAlt?: string;
  /** Czy materiał źródłowy zawiera ilustrację dostępną pod sourceUrl. */
  imageInSource?: boolean;
  imageRights: string;
  /** Akapity streszczenia oddziela pusta linia. */
  summaryPl: string;
};

export const entriesByDay: Record<string, Entry[]> = catalog;

export function dayKey(month: number, day: number): string {
  return `${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
}
