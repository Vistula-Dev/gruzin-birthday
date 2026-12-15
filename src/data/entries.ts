export type Entry = {
  day: number;
  month: number;
  sourceYear: number;
  originalTitle: string;
  sourceUrl: string;
  publicationDate: string;
  imageUrl?: string;
  imageRights: string;
  /** Akapity streszczenia oddziela pusta linia. */
  summaryPl: string;
};

export const entriesByDay: Record<string, Entry[]> = {
  '01-15': [
    { day: 15, month: 1, sourceYear: 2024, originalTitle: 'Przykładowy wpis o zdarzeniu w Polsce', sourceUrl: 'https://example.com/gruzin-birthday-2024', publicationDate: '2024-01-15', imageRights: 'Brak obrazu demonstracyjnego.', summaryPl: 'To demonstracyjny rekord danych przechowywany w repozytorium.' },
    { day: 15, month: 1, sourceYear: 2025, originalTitle: 'Przykładowy wpis z tego samego dnia w kolejnym roku', sourceUrl: 'https://example.com/gruzin-birthday-2025', publicationDate: '2025-01-15', imageRights: 'Brak obrazu demonstracyjnego.', summaryPl: 'Drugi rekord pokazuje, że jeden dzień może mieć wpisy z wielu lat.' }
  ]
};

export function dayKey(month: number, day: number): string {
  return `${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
}
