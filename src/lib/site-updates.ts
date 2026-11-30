import entries from '@/data/site-updates.json';

export type SiteUpdate = {
  at: string;
  zh: string;
  en: string;
  href?: string;
};

// The homepage shows the five latest updates, newest first.
export const recentUpdates: SiteUpdate[] = [...entries]
  .sort((a, b) => Date.parse(b.at) - Date.parse(a.at))
  .slice(0, 5);

// The works those updates link to, newest update first, each once.
export const recentlyUpdatedWorks: string[] = [...new Set(recentUpdates
  .map(update => new URLSearchParams(update.href?.split('?')[1]).get('item'))
  .filter((id): id is string => Boolean(id)))];
