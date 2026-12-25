export const API_BASE_URL =
  import.meta.env.VITE_API_URL ?? "/api/v1";

export interface UserProfile {
  id: string;
  email: string;
  status: string;
  roles: string[];
  totp_enabled: boolean;
  display_name: string;
  promotion_id: string | null;
  program_id: string | null;
  preferred_language: string;
  avatar_path: string | null;
  notification_preferences: {
    in_app: boolean;
    email_announcements: boolean;
    weekly_digest: boolean;
  };
  created_at: string;
  last_login_at: string | null;
}

export interface Announcement {
  id: string;
  title: string;
  content: string;
  category: string;
  target_scope: string;
  target_promotion_ids: string[];
  author_id: string;
  is_pinned: boolean;
  status: string;
  published_at: string;
  expires_at: string | null;
  attachment_name: string | null;
  created_at: string;
}

export interface CalendarEvent {
  id: string;
  title: string;
  description: string;
  category: string;
  location: string;
  starts_at: string;
  ends_at: string;
  organizer_type: string;
  organizer_name: string;
  promotion_id: string | null;
  created_by: string;
  created_at: string;
}

export interface Promotion {
  id: string;
  label: string;
  academic_year: string;
  room: string | null;
  program_id: string;
}

export type SessionKind = "cours" | "intra" | "intra_devoir" | "final";

export interface TimetableSession {
  date: string; // AAAA-MM-JJ
  start_time: string; // HH:MM:SS
  end_time: string;
  kind: SessionKind;
  module_id: string;
  course_code: string;
  course_title: string;
  teacher_name: string;
  room: string | null;
  note: string | null;
  change_note: string | null;
}

export interface ClassInfo {
  id: string;
  label: string;
  room: string | null;
}

export interface CourseModuleSummary {
  id: string;
  promotion_id: string;
  course_code: string;
  course_title: string;
  teacher_name: string;
  start_date: string;
  end_date: string;
  intra_date: string;
  final_date: string;
  total_hours: number;
  slot: "morning" | "midday";
  slot_label: string;
  intra_mode: "exam" | "homework";
  final_room: string | null;
  change_note: string | null;
  days_done: number;
  days_total: number;
  hours_done: number;
}

export interface TimetableWeek {
  promotion: ClassInfo | null;
  week_start: string;
  week_end: string;
  sessions: TimetableSession[];
}

export interface TimetableOverview {
  promotion: ClassInfo | null;
  today: string;
  current_modules: CourseModuleSummary[];
  upcoming_modules: CourseModuleSummary[];
  next_session: TimetableSession | null;
  upcoming_exams: TimetableSession[];
  changes: CourseModuleSummary[];
}

export interface PedagogicalResource {
  id: string;
  title: string;
  resource_type: string;
  course_name: string;
  promotion_id: string | null;
  original_filename: string | null;
  file_size: number | null;
  external_url: string | null;
  uploader_id: string;
  validation_status: string;
  validated_by: string | null;
  created_at: string;
}

export interface Club {
  id: string;
  name: string;
  slug: string;
  category: string;
  description: string;
  manager_id: string | null;
  is_active: boolean;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  notification_type: string;
  title: string;
  body: string;
  link: string | null;
  is_read: boolean;
  channel: string;
  created_at: string;
}

export interface NotificationList {
  unread_count: number;
  items: NotificationItem[];
}

export interface GlobalSearchResult {
  announcements: { id: string; title: string; category: string; published_at?: string }[];
  courses: {
    id: string;
    course_code: string;
    course_title: string;
    teacher_name: string;
    room: string;
    promotion_label: string;
    slot_label: string;
    start_date: string;
    end_date: string;
    total_hours: string;
  }[];
  events: {
    id: string;
    title: string;
    location: string;
    category?: string;
    starts_at?: string;
  }[];
  resources: {
    id: string;
    title: string;
    course_name: string;
    resource_type?: string;
  }[];
  clubs: { id: string; name: string; slug: string; category?: string }[];
}

export interface AssistantSource {
  label: string;
  to: string;
}

export interface AssistantResponse {
  answer: string;
  bullets: string[];
  sources: AssistantSource[];
  suggestions: string[];
  disclaimer: string;
}

function getCsrfToken(): string | null {
  const match = document.cookie.match(/(?:^|;\s*)aris_csrf_token=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

/** Message lisible quand l'API ne donne pas de détail exploitable. */
function errorMessageFor(status: number): string {
  if (status === 401) return "Veuillez vous connecter pour continuer.";
  if (status === 403) return "Vous n'avez pas les droits nécessaires pour cette action.";
  if (status === 404) return "Élément introuvable.";
  if (status === 413) return "Le fichier est trop volumineux.";
  if (status === 422) return "Certaines informations saisies sont invalides.";
  if (status === 429) return "Trop de tentatives. Patientez un instant avant de réessayer.";
  if (status >= 500) return "Le service est momentanément indisponible. Réessayez dans quelques minutes.";
  return `Erreur (${status})`;
}

/**
 * FastAPI renvoie soit un texte, soit une liste d'erreurs de validation ({ msg, loc }) :
 * on ne montre jamais d'objet brut (« [object Object] ») à l'utilisateur.
 */
function readableDetail(detail: unknown): string | null {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail) && detail.length > 0) return "Certaines informations saisies sont invalides.";
  return null;
}

/*
 * Le jeton d'accès vit 15 minutes ; le jeton de renouvellement, 7 jours. Quand l'API répond 401, on
 * renouvelle la session une seule fois (les requêtes simultanées partagent le même renouvellement), puis
 * on rejoue la requête. Sans cela, l'utilisateur serait déconnecté au bout de 15 minutes.
 */
let refreshInFlight: Promise<boolean> | null = null;

function renewSession(): Promise<boolean> {
  refreshInFlight ??= fetch(`${API_BASE_URL}/auth/refresh`, { method: "POST", credentials: "include" })
    .then((r) => r.ok)
    .catch(() => false)
    .finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

function sendRequest(path: string, init: RequestInit, method: string): Promise<Response> {
  const isFormData = init.body instanceof FormData;
  const headers: Record<string, string> = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(init.headers as Record<string, string> | undefined),
  };
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = getCsrfToken(); // relu à chaque envoi : le renouvellement le remplace
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }
  return fetch(`${API_BASE_URL}${path}`, { ...init, method, credentials: "include", headers });
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const method = (init.method ?? "GET").toUpperCase();
  let response = await sendRequest(path, init, method);

  if (response.status === 401 && !path.startsWith("/auth/") && (await renewSession())) {
    response = await sendRequest(path, init, method);
  }

  if (!response.ok) {
    let message = errorMessageFor(response.status);
    try {
      const body = (await response.json()) as { detail?: unknown };
      message = readableDetail(body.detail) ?? message;
    } catch {
      // Conserver le message par défaut
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

const ROLE_LABELS: Record<string, string> = {
  student: "Étudiant",
  delegate: "Délégué",
  club_manager: "Responsable de club",
  teacher: "Enseignant",
  admin: "Administration",
};

/** Libellé français d'un rôle technique (student → Étudiant). */
export function roleLabel(role: string): string {
  return ROLE_LABELS[role] ?? role;
}
