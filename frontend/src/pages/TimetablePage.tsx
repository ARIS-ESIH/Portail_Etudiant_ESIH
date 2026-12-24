import { useCallback, useEffect, useMemo, useState } from "react";
import { EmptyState, ErrorState, SkeletonCards } from "@/components/UiStates";
import {
  apiFetch,
  CourseModuleSummary,
  Promotion,
  TimetableSession,
  TimetableWeek,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  addDays,
  dayName,
  formatHour,
  formatShortDate,
  KIND_LABELS,
  parseDay,
  roomLabel,
  toIsoDay,
} from "@/lib/timetable";
import "@/styles/timetable.css";

const SLOTS = [
  { key: "08", label: "8 h – 11 h" },
  { key: "11", label: "11 h – 14 h" },
];

function weekRangeLabel(start: string, end: string): string {
  const s = parseDay(start);
  const e = parseDay(end);
  const sameMonth = s.getMonth() === e.getMonth();
  const fmt = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long" });
  return sameMonth
    ? `${s.getDate()} – ${fmt.format(e)} ${e.getFullYear()}`
    : `${fmt.format(s)} – ${fmt.format(e)} ${e.getFullYear()}`;
}

function SessionCell({ session }: { session: TimetableSession }) {
  return (
    <article className={`tt-session tt-kind-${session.kind}`}>
      <div className="tt-session-top">
        <span className="tt-session-code">{session.course_code}</span>
        {session.kind !== "cours" && <span className="tt-session-kind">{KIND_LABELS[session.kind]}</span>}
      </div>
      <strong className="tt-session-title">{session.course_title}</strong>
      <span className="tt-session-meta">
        {session.teacher_name} · {roomLabel(session.room)}
      </span>
      {session.note && <span className="tt-session-note">{session.note}</span>}
      {session.change_note && (
        <span className="tt-session-change" title={session.change_note}>
          ⚠ Changement signalé
        </span>
      )}
    </article>
  );
}

function FinalDayCell({ sessions }: { sessions: TimetableSession[] }) {
  const room = sessions.find((s) => s.room)?.room ?? null;
  return (
    <article className="tt-session tt-kind-final tt-final-day">
      <span className="tt-session-kind">Journée d&apos;examens finaux</span>
      <strong className="tt-session-title">{sessions.map((s) => s.course_title).join(" · ")}</strong>
      <span className="tt-session-meta">8 h – 14 h · niveaux mélangés</span>
      <span className="tt-session-note">
        {room ? roomLabel(room) : "Salle d'examen communiquée par l'administration"}
      </span>
    </article>
  );
}

function ModuleCard({ module, current }: { module: CourseModuleSummary; current: boolean }) {
  const pct = module.days_total ? Math.round((module.days_done / module.days_total) * 100) : 0;
  return (
    <article className={`card tt-module${current ? " tt-module-current" : ""}`}>
      <div className="tt-module-top">
        <span className="badge badge-navy">{module.course_code}</span>
        <span className="badge">{module.slot_label}</span>
        <span className="badge">{module.total_hours} h</span>
      </div>
      <h3 className="tt-module-title">{module.course_title}</h3>
      <p className="muted tt-module-teacher">{module.teacher_name}</p>
      {current && (
        <>
          <div
            className="tt-progress"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={module.total_hours}
            aria-valuenow={module.hours_done}
            aria-label={`Avancement : ${module.hours_done} h sur ${module.total_hours} h`}
          >
            <span style={{ width: `${pct}%` }} />
          </div>
          <p className="tt-module-progress-label">
            {module.hours_done} h effectuées sur {module.total_hours} h
          </p>
        </>
      )}
      <dl className="tt-module-dates">
        <div>
          <dt>Période</dt>
          <dd>
            {formatShortDate(module.start_date)} → {formatShortDate(module.end_date)}
          </dd>
        </div>
        <div>
          <dt>Intra</dt>
          <dd>
            {dayName(module.intra_date)} {formatShortDate(module.intra_date)}
            {module.intra_mode === "homework" ? " · devoir" : " · en classe"}
          </dd>
        </div>
        <div>
          <dt>Final</dt>
          <dd>
            {dayName(module.final_date)} {formatShortDate(module.final_date)}
          </dd>
        </div>
      </dl>
      {module.change_note && (
        <div className="alert alert-warn tt-module-change">
          <strong>Changement :</strong> {module.change_note}
        </div>
      )}
    </article>
  );
}

export function TimetablePage() {
  const { hasRole } = useAuth();
  const privileged = hasRole("admin", "teacher");
  const [weekRef, setWeekRef] = useState<string>(() => toIsoDay(new Date()));
  const [week, setWeek] = useState<TimetableWeek | null>(null);
  const [modules, setModules] = useState<CourseModuleSummary[]>([]);
  const [promotions, setPromotions] = useState<Promotion[]>([]);
  const [promoId, setPromoId] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const todayIso = toIsoDay(new Date());

  useEffect(() => {
    if (!privileged) return;
    apiFetch<Promotion[]>("/users/promotions")
      .then(setPromotions)
      .catch(() => setPromotions([]));
  }, [privileged]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const promoParam = promoId ? `&promotion_id=${promoId}` : "";
    try {
      const [w, mods] = await Promise.all([
        apiFetch<TimetableWeek>(`/timetable?week_start=${weekRef}${promoParam}`),
        apiFetch<CourseModuleSummary[]>(`/timetable/modules?${promoParam.slice(1)}`),
      ]);
      setWeek(w);
      setModules(mods);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger l'emploi du temps.");
    } finally {
      setLoading(false);
    }
  }, [weekRef, promoId]);

  useEffect(() => {
    void load();
  }, [load]);

  const days = useMemo(() => {
    if (!week) return [];
    return [0, 1, 2, 3, 4].map((offset) => {
      const iso = addDays(week.week_start, offset);
      const sessions = week.sessions.filter((s) => s.date === iso);
      return {
        iso,
        sessions,
        finals: sessions.filter((s) => s.kind === "final"),
      };
    });
  }, [week]);

  const current = modules.filter((m) => m.start_date <= todayIso && todayIso <= m.end_date);
  const upcoming = modules.filter((m) => m.start_date > todayIso).slice(0, 4);
  const isCurrentWeek = week ? week.week_start <= todayIso && todayIso <= week.week_end : false;

  return (
    <section aria-labelledby="titre-edt" className="tt-page">
      <div className="page-header tt-header">
        <div>
          <p className="tt-eyebrow">Rythme intensif · 8 h – 14 h</p>
          <h1 id="titre-edt">Emploi du temps</h1>
          <p className="muted tt-intro">
            Deux matières par bloc, 3 h chacune par jour. Intra le vendredi de mi-parcours, finaux le
            dernier vendredi.
          </p>
        </div>
        <div className="tt-header-side">
          {week?.promotion && (
            <div className="tt-class-chip" aria-label="Votre classe">
              <span className="tt-class-label">{week.promotion.label}</span>
              <span className="tt-class-room">{roomLabel(week.promotion.room)}</span>
            </div>
          )}
          {privileged && promotions.length > 0 && (
            <label className="tt-class-select">
              <span className="sr-only">Choisir une classe</span>
              <select value={promoId} onChange={(e) => setPromoId(e.target.value)}>
                <option value="">Ma classe</option>
                {promotions.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      </div>

      {loading && <SkeletonCards count={3} />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && week && !week.promotion && (
        <EmptyState
          title="Classe non renseignée"
          description="Indiquez votre classe (L1A, L1B, L2, L3 ou L4) dans votre profil pour afficher votre emploi du temps."
          actionLabel="Ouvrir mon profil"
          actionTo="/profil"
        />
      )}

      {!loading && !error && week?.promotion && (
        <>
          {current.length > 0 && (
            <section aria-labelledby="titre-bloc" className="tt-section">
              <h2 id="titre-bloc" className="tt-section-title">
                Bloc en cours
              </h2>
              <div className="tt-modules-grid">
                {current.map((m) => (
                  <ModuleCard key={m.id} module={m} current />
                ))}
              </div>
            </section>
          )}

          <section aria-labelledby="titre-semaine" className="tt-section">
            <div className="tt-week-nav">
              <h2 id="titre-semaine" className="tt-section-title">
                Semaine du {weekRangeLabel(week.week_start, week.week_end)}
              </h2>
              <div className="tt-week-buttons">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setWeekRef(addDays(week.week_start, -7))}
                  aria-label="Semaine précédente"
                >
                  ←
                </button>
                {!isCurrentWeek && (
                  <button type="button" className="btn btn-secondary" onClick={() => setWeekRef(todayIso)}>
                    Cette semaine
                  </button>
                )}
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setWeekRef(addDays(week.week_start, 7))}
                  aria-label="Semaine suivante"
                >
                  →
                </button>
              </div>
            </div>

            {week.sessions.length === 0 ? (
              <EmptyState
                title="Aucune séance cette semaine"
                description="Aucun cours n'est planifié pour votre classe sur cette période (congé ou planning pas encore publié)."
              />
            ) : (
              <div className="tt-week" role="table" aria-label="Séances de la semaine">
                <div className="tt-week-head" role="row">
                  <span className="tt-slot-head" role="columnheader">
                    <span className="sr-only">Créneau</span>
                  </span>
                  {days.map((d) => (
                    <span
                      key={d.iso}
                      role="columnheader"
                      className={`tt-day-head${d.iso === todayIso ? " tt-today" : ""}`}
                    >
                      <span>{dayName(d.iso)}</span>
                      <small>{formatShortDate(d.iso)}</small>
                    </span>
                  ))}
                </div>
                {SLOTS.map((slot, slotIndex) => (
                  <div key={slot.key} className="tt-week-row" role="row">
                    <span className="tt-slot-head" role="rowheader">
                      {slot.label}
                    </span>
                    {days.map((d) => {
                      if (d.finals.length > 0) {
                        return slotIndex === 0 ? (
                          <div key={d.iso} role="cell" className="tt-cell tt-cell-span">
                            <FinalDayCell sessions={d.finals} />
                          </div>
                        ) : null;
                      }
                      const s = d.sessions.find((x) => x.start_time.startsWith(slot.key));
                      return (
                        <div
                          key={d.iso}
                          role="cell"
                          className={`tt-cell${d.iso === todayIso ? " tt-today" : ""}`}
                        >
                          {s ? <SessionCell session={s} /> : <span className="tt-empty">—</span>}
                        </div>
                      );
                    })}
                  </div>
                ))}
              </div>
            )}

            {/* Vue mobile : liste par jour */}
            <ol className="tt-day-list">
              {days
                .filter((d) => d.sessions.length > 0)
                .map((d) => (
                  <li key={d.iso} className={`tt-day-item${d.iso === todayIso ? " tt-today" : ""}`}>
                    <h3>
                      {d.iso === todayIso ? "Aujourd'hui" : dayName(d.iso)}{" "}
                      <small>{formatShortDate(d.iso)}</small>
                    </h3>
                    {d.finals.length > 0 ? (
                      <FinalDayCell sessions={d.finals} />
                    ) : (
                      d.sessions.map((s) => (
                        <div key={`${s.module_id}-${s.start_time}`} className="tt-day-slot">
                          <span className="tt-day-time">
                            {formatHour(s.start_time)}
                            <br />
                            {formatHour(s.end_time)}
                          </span>
                          <SessionCell session={s} />
                        </div>
                      ))
                    )}
                  </li>
                ))}
            </ol>

            <p className="tt-legend" aria-label="Légende">
              <span className="tt-legend-item tt-kind-cours">Cours</span>
              <span className="tt-legend-item tt-kind-intra">Intra en classe</span>
              <span className="tt-legend-item tt-kind-intra_devoir">Intra · devoir à rendre lundi</span>
              <span className="tt-legend-item tt-kind-final">Journée des finaux</span>
            </p>
          </section>

          {upcoming.length > 0 && (
            <section aria-labelledby="titre-avenir" className="tt-section">
              <h2 id="titre-avenir" className="tt-section-title">
                Matières à venir
              </h2>
              <div className="tt-modules-grid">
                {upcoming.map((m) => (
                  <ModuleCard key={m.id} module={m} current={false} />
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </section>
  );
}
