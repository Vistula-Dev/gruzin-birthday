import { readFile } from 'node:fs/promises';

const catalog = JSON.parse(await readFile(new URL('../src/data/entries.json', import.meta.url), 'utf8'));
const errors = [];
let count = 0;
const urls = new Set();
const required = ['eventDate', 'publicationDate', 'originalTitle', 'sourceUrl', 'imageRights', 'summaryPl'];
const validDate = (value) => {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.valueOf()) && date.toISOString().slice(0, 10) === value;
};
const validUrl = (value) => {
  try { const url = new URL(value); return ['http:', 'https:'].includes(url.protocol) && !!url.hostname && !url.username && !url.password; }
  catch { return false; }
};
if (!catalog || typeof catalog !== 'object' || Array.isArray(catalog)) errors.push('Katalog musi być obiektem.');
else for (const [key, entries] of Object.entries(catalog)) {
  if (!/^\d{2}-\d{2}$/.test(key) || !validDate(`2000-${key}`)) errors.push(`${key}: niepoprawny klucz.`);
  if (!Array.isArray(entries) || entries.length === 0) { errors.push(`${key}: wymagana niepusta tablica.`); continue; }
  for (const [index, entry] of entries.entries()) {
    count++;
    const label = `${key}[${index}]`;
    if (!entry || typeof entry !== 'object' || Array.isArray(entry)) { errors.push(`${label}: niepoprawny wpis.`); continue; }
    for (const field of required) if (typeof entry[field] !== 'string' || !entry[field].trim()) errors.push(`${label}: brak pola ${field}.`);
    for (const field of ['originalTitle', 'summaryPl', 'imageRights']) {
      if (typeof entry[field] === 'string' && /\p{L}\?+\p{L}/u.test(entry[field])) errors.push(`${label}: możliwy błąd kodowania w polu ${field}.`);
    }
    for (const field of ['eventDate', 'publicationDate']) if (!validDate(entry[field])) errors.push(`${label}: niepoprawna data ${field}.`);
    if (validDate(entry.eventDate) && entry.eventDate.slice(5) !== key) errors.push(`${label}: data zdarzenia nie odpowiada kluczowi.`);
    if (validDate(entry.eventDate) && validDate(entry.publicationDate) && entry.eventDate > entry.publicationDate) errors.push(`${label}: zdarzenie po publikacji.`);
    if (!validUrl(entry.sourceUrl)) errors.push(`${label}: niepoprawny URL źródła.`);
    else {
      const host = new URL(entry.sourceUrl).hostname.toLowerCase();
      if (host === 'example.com' || host.endsWith('.example.com') || host === 'example.org' || host.endsWith('.example.org') || host === 'example.net' || host.endsWith('.example.net') || host === 'localhost' || host.endsWith('.invalid') || host.endsWith('.test')) errors.push(`${label}: domena demonstracyjna.`);
      if (urls.has(entry.sourceUrl)) errors.push(`${label}: powtórzony URL źródła.`);
      urls.add(entry.sourceUrl);
    }
    if (entry.imageUrl !== undefined && !validUrl(entry.imageUrl)) errors.push(`${label}: niepoprawny URL obrazu.`);
    if (entry.imageUrl && (typeof entry.imageAlt !== 'string' || !entry.imageAlt.trim())) errors.push(`${label}: obraz wymaga tekstu alternatywnego imageAlt.`);
    if (entry.imageInSource !== undefined && typeof entry.imageInSource !== 'boolean') errors.push(`${label}: imageInSource musi być wartością logiczną.`);
    if ([entry.originalTitle, entry.summaryPl].some((value) => typeof value === 'string' && /demonstracyjn|przykładowy wpis/i.test(value))) errors.push(`${label}: rekord demonstracyjny.`);
  }
}
if (count < 5) errors.push(`Za mało wpisów: ${count}; obecne minimum to 5.`);
if (errors.length) { console.error(errors.join('\n')); process.exitCode = 1; }
else console.log(`Katalog poprawny: ${count} wpisów.`);
