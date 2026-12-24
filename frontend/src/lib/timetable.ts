import type { SessionKind, TimetableSession } from "@/lib/api";

const DAYS = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"];

/** Parse une date AAAA-MM-JJ en date locale (sans décalage de fuseau). */
export function parseDay(iso: string): Date {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, (m || 1) - 1, d || 1);
}

export function toIsoDay(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(iso: string, days: number): string {
  const d = parseDay(iso);
  d.setDate(d.getDate() + days);
  return toIsoDay(d);
}

export function formatHour(t: string): string {
  const [h, m] = t.split(":");
  return m && m !== "00" ? `${Number(h)} h ${m}` : `${Number(h)} h`;
}

export function formatShortDate(iso: string): string {
  return new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" }).format(parseDay(iso));
}

export function dayName(iso: string): string {
  return DAYS[parseDay(iso).getDay()];
}

export function relativeDay(iso: string, todayIso: string): string {
  if (iso === todayIso) return "Aujourd'hui";
  if (iso === addDays(todayIso, 1)) return "Demain";
  return `${dayName(iso)} ${formatShortDate(iso)}`;
}

export function roomLabel(room: string | null): string {
  if (!room) return "Salle à confirmer";
  return /^(salle|labo|amphi)/i.test(room) ? room : `Salle ${room}`;
}

export const KIND_LABELS: Record<SessionKind, string> = {
  cours: "Cours",
  intra: "Intra",
  intra_devoir: "Intra · devoir",
  final: "Finaux",
};

export function sessionStart(s: TimetableSession): Date {
  const d = parseDay(s.date);
  const [h, m] = s.start_time.split(":").map(Number);
  d.setHours(h || 0, m || 0, 0, 0);
  return d;
}

export function sessionEnd(s: TimetableSession): Date {
  const d = parseDay(s.date);
  const [h, m] = s.end_time.split(":").map(Number);
  d.setHours(h || 0, m || 0, 0, 0);
  return d;
}

export function countdownLabel(s: TimetableSession, now = new Date()): string | null {
  const start = sessionStart(s);
  const end = sessionEnd(s);
  if (now >= start && now < end) return "En cours";
  const diff = Math.round((start.getTime() - now.getTime()) / 60000);
  if (diff <= 0 || diff > 24 * 60) return null;
  if (diff < 60) return `Dans ${diff} min`;
  const h = Math.floor(diff / 60);
  const m = diff % 60;
  return m > 0 ? `Dans ${h} h ${m}` : `Dans ${h} h`;
}
