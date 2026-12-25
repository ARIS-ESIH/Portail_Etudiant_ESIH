from __future__ import annotations

import unicodedata
from datetime import UTC, date, datetime, timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limiter
from app.db.session import get_db
from app.modules.announcements.models import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.audit.service import extract_client_ip
from app.modules.auth.dependencies import get_optional_current_user
from app.modules.clubs.models import Club
from app.modules.events.models import Event
from app.modules.notifications.models import Notification
from app.modules.resources.models import Resource, ValidationStatus
from app.modules.timetable import service as tt
from app.modules.timetable.models import CourseModule
from app.modules.users.models import Promotion, RoleName, User

router = APIRouter(prefix="/assistant", tags=["Assistant IA"])

DISCLAIMER_TEXT = (
    "Cet assistant peut faire des erreurs. Vérifiez toujours les informations critiques "
    "via les sources officielles ci-dessous."
)

DAYS_FR = {
    1: "Lundi",
    2: "Mardi",
    3: "Mercredi",
    4: "Jeudi",
    5: "Vendredi",
    6: "Samedi",
    7: "Dimanche",
}


class AssistantRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=400)


class AssistantSource(BaseModel):
    label: str
    to: str


class AssistantResponse(BaseModel):
    answer: str
    bullets: list[str]
    sources: list[AssistantSource]
    suggestions: list[str]
    disclaimer: str = DISCLAIMER_TEXT


def _normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).strip()


def _format_time(t: object) -> str:
    s = str(t)
    return s[:5].replace(":", " h ")


def _format_dt_fr(dt: datetime) -> str:
    return dt.strftime("%d/%m/%Y à %H h %M")


def _extract_keyword(raw_question: str) -> str | None:
    stopwords = {
        "quel",
        "quelle",
        "quels",
        "quelles",
        "est",
        "sont",
        "mon",
        "ma",
        "mes",
        "ton",
        "les",
        "des",
        "une",
        "pour",
        "dans",
        "avec",
        "sur",
        "plus",
        "voir",
        "trouver",
        "chercher",
        "recherche",
        "annonce",
        "annonces",
        "ressource",
        "ressources",
        "cours",
        "examen",
        "examens",
        "club",
        "clubs",
        "sujet",
        "sujets",
        "ancien",
        "anciens",
        "prochain",
        "prochains",
        "maintenant",
        "aujourd",
        "hui",
    }
    words = [w.strip(" ?!.,;:'\"()") for w in raw_question.split()]
    candidates = [w for w in words if len(w) >= 3 and _normalize(w) not in stopwords]
    return candidates[-1] if candidates else None


def _room_label(room: str | None) -> str:
    if not room:
        return "Salle à confirmer"
    return room if _normalize(room).startswith(("salle", "labo", "amphi")) else f"Salle {room}"


def _day_label(d: date, today: date) -> str:
    if d == today:
        return "Aujourd'hui"
    if d == today + timedelta(days=1):
        return "Demain"
    return f"{DAYS_FR[d.isoweekday()]} {d:%d/%m}"


async def _class_planning(db: AsyncSession, user_promo_id) -> tuple[Promotion | None, list[CourseModule]]:
    if user_promo_id is None:
        return None, []
    promo = (await db.execute(select(Promotion).where(Promotion.id == user_promo_id))).scalar_one_or_none()
    if promo is None:
        return None, []
    modules = (
        await db.execute(
            select(CourseModule).where(CourseModule.promotion_id == promo.id).order_by(CourseModule.start_date)
        )
    ).scalars().all()
    return promo, tt.sort_modules(list(modules))


ASSISTANT_MAX_QUESTIONS = 30
ASSISTANT_WINDOW_SECONDS = 300


@router.post("/ask", response_model=AssistantResponse)
async def ask_assistant(
    payload: AssistantRequest,
    request: Request,
    current_user: User | None = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> AssistantResponse:
    """Assistant IA du portail ancré strictement sur les données autorisées de l'utilisateur."""
    # Plafond d'usage (annexe C, point 4) : par compte si connecté, sinon par adresse IP
    who = f"user:{current_user.id}" if current_user else f"ip:{extract_client_ip(request) or 'unknown'}"
    allowed, retry_after = rate_limiter.check(
        f"assistant:{who}", ASSISTANT_MAX_QUESTIONS, ASSISTANT_WINDOW_SECONDS
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Vous avez posé beaucoup de questions d'un coup. Patientez un instant avant de recommencer.",
            headers={"Retry-After": str(retry_after)},
        )
    q_raw = payload.question.strip()
    q = _normalize(q_raw)

    # Garde-fous explicites : notes, données privées d'autrui, décisions administratives
    if any(
        kw in q
        for kw in (
            "note",
            "notes",
            "bulletin",
            "moyenne",
            "releve",
            "mot de passe d",
            "email de",
            "numero de",
            "telephone de",
            "valider mon inscription",
            "derogation",
        )
    ):
        return AssistantResponse(
            answer=(
                "Je ne peux pas consulter de notes, d'informations privées d'un autre étudiant "
                "ni prendre de décision administrative."
            ),
            bullets=[
                "Les notes et décisions administratives relèvent exclusivement de la direction académique de l'ESIH.",
                "Vous pouvez consulter vos annonces officielles ou votre calendrier depuis le portail.",
            ],
            sources=[
                AssistantSource(label="Voir les annonces officielles", to="/annonces"),
                AssistantSource(label="Politique de confidentialité", to="/confidentialite"),
            ],
            suggestions=["Mon emploi du temps", "Mes annonces", "Mes prochains examens"],
        )

    # Visiteur non connecté : aide à la navigation et informations publiques uniquement
    if current_user is None:
        if any(kw in q for kw in ("club", "aris", "activite")):
            clubs = (
                await db.execute(select(Club).where(Club.is_active.is_(True)).limit(5))
            ).scalars().all()
            bullets = [f"{c.name} — {c.category}" for c in clubs] or [
                "Consultez la page Clubs pour découvrir la vie associative ESIH."
            ]
            return AssistantResponse(
                answer="Voici les clubs actifs sur le campus ESIH :",
                bullets=bullets,
                sources=[AssistantSource(label="Découvrir les clubs", to="/clubs")],
                suggestions=["Comment me connecter ?", "Voir les services du portail"],
            )

        return AssistantResponse(
            answer=(
                "Connectez-vous avec votre compte ESIH (@esih.edu) pour que je puisse consulter "
                "votre emploi du temps, vos annonces ciblées, vos examens et vos notifications."
            ),
            bullets=[
                "Emploi du temps personnalisé par promotion",
                "Annonces officielles et alertes en temps réel",
                "Ressources pédagogiques validées par les enseignants",
            ],
            sources=[
                AssistantSource(label="Se connecter (@esih.edu)", to="/connexion"),
                AssistantSource(label="Créer un compte étudiant", to="/inscription"),
                AssistantSource(label="Découvrir les clubs", to="/clubs"),
            ],
            suggestions=["Quels sont les clubs actifs ?", "Comment créer un compte ?"],
        )

    # Utilisateur authentifié : strictement limité à sa promotion / ses droits
    user_promo_id = current_user.profile.promotion_id if current_user.profile else None
    is_admin = current_user.has_role(RoleName.ADMIN)
    now = datetime.now(UTC)

    # 1. Changements d'emploi du temps (matières en cours ou à venir de la classe)
    if any(kw in q for kw in ("changement", "annul", "deplac", "modif", "remplac")):
        promo, modules = await _class_planning(db, user_promo_id)
        today = tt.today_esih()
        changed = [
            m for m in modules
            if m.change_note and m.change_note.strip() and tt.end_date(m) >= today
        ][:6]
        if changed:
            bullets = [
                f"{m.course_title} ({tt.SLOT_LABELS.get(m.slot, m.slot)}, "
                f"du {m.start_date:%d/%m} au {tt.end_date(m):%d/%m}) — {m.change_note}"
                for m in changed
            ]
            return AssistantResponse(
                answer=f"J'ai trouvé {len(changed)} changement(s) signalé(s) sur votre emploi du temps :",
                bullets=bullets,
                sources=[AssistantSource(label="Voir l'emploi du temps complet", to="/emploi-du-temps")],
                suggestions=["Mon prochain cours", "Mes prochains examens", "Mes annonces"],
            )
        return AssistantResponse(
            answer="Aucun changement n'est signalé sur votre emploi du temps pour le moment.",
            bullets=["Vos matières en cours restent maintenues selon le planning prévu."],
            sources=[AssistantSource(label="Voir l'emploi du temps", to="/emploi-du-temps")],
            suggestions=["Mon prochain cours", "Mes annonces", "Mes prochains examens"],
        )

    # 2a. Navigation rapide / Profil (avant l'emploi du temps : « profil » contient « prof »)
    if any(kw in q for kw in ("profil", "mon compte", "2fa", "securite", "mot de passe")):
        return AssistantResponse(
            answer=(
                "Vous pouvez gérer votre profil, vos préférences de notification et la double "
                "authentification (2FA) depuis votre espace compte."
            ),
            bullets=[
                "Mettre à jour votre nom affiché ou votre langue",
                "Activer ou vérifier la 2FA (TOTP)",
                "Régler vos alertes par e-mail et dans le portail",
            ],
            sources=[AssistantSource(label="Ouvrir mon profil", to="/profil")],
            suggestions=["Mon emploi du temps", "Mes notifications"],
        )

    # 2b. Ressources pédagogiques & anciens sujets (avant cours/examens : « sujets d'examen »)
    if any(kw in q for kw in ("ressource", "sujet", "pdf", "support", "revis", "bibliotheque")):
        kw_filter = _extract_keyword(q_raw)
        stmt = select(Resource).where(Resource.validation_status == ValidationStatus.APPROVED.value)
        if kw_filter:
            pat = f"%{kw_filter}%"
            filtered = (
                await db.execute(
                    stmt.where(or_(Resource.title.ilike(pat), Resource.course_name.ilike(pat)))
                    .order_by(desc(Resource.created_at))
                    .limit(5)
                )
            ).scalars().all()
        else:
            filtered = []
        if not filtered:
            filtered = (
                await db.execute(stmt.order_by(desc(Resource.created_at)).limit(5))
            ).scalars().all()
        if not filtered:
            return AssistantResponse(
                answer="Aucune ressource validée n'est disponible pour le moment.",
                bullets=["Les enseignants publient et valident les supports de cours dans la bibliothèque."],
                sources=[AssistantSource(label="Ouvrir les ressources", to="/ressources")],
                suggestions=["Mon emploi du temps", "Mes prochains examens"],
            )
        bullets = [
            f"{r.title} — {r.course_name} ({r.resource_type})"
            for r in filtered
        ]
        return AssistantResponse(
            answer="Voici les ressources pédagogiques validées disponibles :",
            bullets=bullets,
            sources=[AssistantSource(label="Accéder aux ressources", to="/ressources")],
            suggestions=["Mes prochains examens", "Mon emploi du temps"],
        )

    # 2. Prochain cours / bloc intensif en cours
    timetable_keywords = (
        "cours", "emploi du temps", "horaire", "salle", "maintenant", "aujourd", "demain", "prof",
        "matiere", "bloc",
    )
    if any(kw in q for kw in timetable_keywords):
        promo, modules = await _class_planning(db, user_promo_id)
        today = tt.today_esih()
        now_local = tt.now_esih()
        upcoming = [
            sess
            for sess in tt.build_sessions(
                modules, promo.room if promo else None, today, today + timedelta(weeks=6)
            )
            if sess.ends_at > now_local and sess.kind != tt.KIND_FINAL
        ]
        if not upcoming:
            return AssistantResponse(
                answer="Aucune séance n'est prévue prochainement pour votre classe.",
                bullets=["Vérifiez votre classe dans votre profil ou consultez les annonces officielles."],
                sources=[
                    AssistantSource(label="Voir l'emploi du temps", to="/emploi-du-temps"),
                    AssistantSource(label="Ouvrir mon profil", to="/profil"),
                ],
                suggestions=["Mes annonces", "Mes prochains examens"],
            )
        nxt = upcoming[0]
        kind_label = {
            tt.KIND_INTRA: "Examen intra",
            tt.KIND_INTRA_HOMEWORK: "Cours (devoir intra)",
        }.get(nxt.kind, "Cours")
        bullets = [
            f"{nxt.course_title} ({nxt.course_code}) — {kind_label}",
            f"{_day_label(nxt.date, today)}, {_format_time(nxt.start_time)} – {_format_time(nxt.end_time)}",
            _room_label(nxt.room),
            f"Avec {nxt.teacher_name}",
        ]
        if nxt.note:
            bullets.append(f"Note : {nxt.note}")
        if nxt.change_note:
            bullets.append(f"Changement signalé : {nxt.change_note}")
        parallel = [
            m for m in modules
            if tt.is_active_on(m, nxt.date) and m.id != nxt.module_id
        ]
        for m in parallel:
            bullets.append(f"En parallèle ce bloc : {m.course_title} ({tt.SLOT_LABELS.get(m.slot, m.slot)})")
        return AssistantResponse(
            answer="Votre prochain cours est :",
            bullets=bullets,
            sources=[AssistantSource(label="Voir l'emploi du temps", to="/emploi-du-temps")],
            suggestions=["Mes prochains examens", "Changements d'emploi du temps", "Mes ressources"],
        )

    # 3. Notifications / Alertes
    if any(kw in q for kw in ("notification", "alerte", "non lu")):
        notifs = (
            await db.execute(
                select(Notification)
                .where(Notification.recipient_id == current_user.id)
                .order_by(desc(Notification.created_at))
                .limit(5)
            )
        ).scalars().all()
        unread = sum(1 for n in notifs if not n.is_read)
        if not notifs:
            return AssistantResponse(
                answer="Vous n'avez aucune notification pour le moment.",
                bullets=["Les nouvelles annonces et mises à jour de votre promotion apparaîtront ici."],
                sources=[AssistantSource(label="Ouvrir les notifications", to="/notifications")],
                suggestions=["Mon emploi du temps", "Mes annonces"],
            )
        bullets = [
            f"{'[Non lu] ' if not n.is_read else ''}{n.title}" + (f" — {n.body[:90]}" if n.body else "")
            for n in notifs
        ]
        return AssistantResponse(
            answer=f"Vous avez {unread} notification(s) non lue(s) parmi vos dernières alertes :",
            bullets=bullets,
            sources=[AssistantSource(label="Gérer mes notifications", to="/notifications")],
            suggestions=["Mes annonces", "Mon emploi du temps"],
        )

    # 4. Examens, calendrier et échéances
    if any(kw in q for kw in ("examen", "intra", "final", "echeance", "calendrier", "evenement", "date", "quand")):
        promo, modules = await _class_planning(db, user_promo_id)
        today = tt.today_esih()
        exam_sessions = [
            sess
            for sess in tt.build_sessions(
                modules, promo.room if promo else None, today, today + timedelta(weeks=8)
            )
            if sess.kind != tt.KIND_CLASS and sess.ends_at > tt.now_esih()
        ]
        exam_bullets: list[str] = []
        final_days: set[date] = set()
        for sess in exam_sessions:
            when = _day_label(sess.date, today)
            if sess.kind == tt.KIND_FINAL:
                if sess.date in final_days:
                    continue
                final_days.add(sess.date)
                titles = ", ".join(
                    x.course_title for x in exam_sessions if x.kind == tt.KIND_FINAL and x.date == sess.date
                )
                exam_bullets.append(
                    f"{when} — Journée d'examens finaux : {titles} (salle communiquée par l'administration)"
                )
            elif sess.kind == tt.KIND_INTRA:
                exam_bullets.append(
                    f"{when}, {_format_time(sess.start_time)} — Intra {sess.course_title} ({_room_label(sess.room)})"
                )
            else:
                detail = (sess.note or "").removeprefix("Intra : ")
                exam_bullets.append(f"{when} — Intra {sess.course_title} : {detail}")
        exam_bullets = exam_bullets[:5]
        ev_rows = (
            await db.execute(
                select(Event).where(Event.starts_at >= now).order_by(Event.starts_at).limit(20)
            )
        ).scalars().all()
        visible = [
            e
            for e in ev_rows
            if is_admin or e.promotion_id is None or e.promotion_id == user_promo_id
        ]
        if "examen" in q:
            exam_only = [e for e in visible if "exam" in _normalize(e.category) or "exam" in _normalize(e.title)]
            if exam_only:
                visible = exam_only
        visible = visible[:5]
        if exam_bullets and ("examen" in q or "intra" in q or "final" in q or not visible):
            return AssistantResponse(
                answer="Voici vos prochaines évaluations :",
                bullets=exam_bullets,
                sources=[
                    AssistantSource(label="Voir l'emploi du temps", to="/emploi-du-temps"),
                    AssistantSource(label="Voir le calendrier", to="/calendrier"),
                ],
                suggestions=["Mon prochain cours", "Mes ressources", "Mes annonces"],
            )
        if not visible:
            return AssistantResponse(
                answer="Aucun examen ou événement n'est planifié pour le moment dans votre calendrier.",
                bullets=["Consultez régulièrement le calendrier pour les nouvelles dates académiques."],
                sources=[AssistantSource(label="Ouvrir le calendrier", to="/calendrier")],
                suggestions=["Mes annonces", "Mon emploi du temps"],
            )
        bullets = [
            f"{e.title} ({e.category}) — {_format_dt_fr(e.starts_at)} · {e.location}"
            for e in visible
        ]
        return AssistantResponse(
            answer="Voici vos prochaines échéances et événements :",
            bullets=bullets,
            sources=[AssistantSource(label="Voir le calendrier complet", to="/calendrier")],
            suggestions=["Mon emploi du temps", "Mes ressources", "Mes annonces"],
        )

    # 6. Clubs
    if any(kw in q for kw in ("club", "aris", "association", "adhesion")):
        clubs = (
            await db.execute(select(Club).where(Club.is_active.is_(True)).limit(6))
        ).scalars().all()
        bullets = [f"{c.name} ({c.category}) — {c.description[:100]}" for c in clubs] or [
            "Aucun club actif trouvé pour le moment."
        ]
        return AssistantResponse(
            answer="Voici les clubs actifs à l'ESIH :",
            bullets=bullets,
            sources=[AssistantSource(label="Voir tous les clubs", to="/clubs")],
            suggestions=["Mes prochains examens", "Mes annonces"],
        )

    # 7. Annonces officielles (ou recherche par mot-clé)
    if any(kw in q for kw in ("annonce", "info", "officiel", "communique", "nouvelle")):
        kw_filter = _extract_keyword(q_raw)
        ann_rows = (
            await db.execute(
                select(Announcement)
                .where(Announcement.status == AnnouncementStatus.PUBLISHED.value)
                .order_by(desc(Announcement.is_pinned), desc(Announcement.published_at))
                .limit(20)
            )
        ).scalars().all()
        visible_ann = [
            a
            for a in ann_rows
            if is_admin
            or a.target_scope == AnnouncementScope.GLOBAL.value
            or (user_promo_id is not None and user_promo_id in {p.id for p in a.target_promotions})
        ]
        if kw_filter:
            nk = _normalize(kw_filter)
            matched = [a for a in visible_ann if nk in _normalize(a.title) or nk in _normalize(a.content)]
            if matched:
                visible_ann = matched
        visible_ann = visible_ann[:5]
        if not visible_ann:
            return AssistantResponse(
                answer="Aucune annonce officielle récente ne correspond à votre promotion.",
                bullets=["Consultez la page Annonces pour vérifier les dernières publications."],
                sources=[AssistantSource(label="Voir les annonces", to="/annonces")],
                suggestions=["Mon emploi du temps", "Mes prochains examens"],
            )
        bullets = [
            f"{'[Épinglée] ' if a.is_pinned else ''}{a.title} ({a.category})"
            for a in visible_ann
        ]
        return AssistantResponse(
            answer="Voici les annonces officielles récentes qui vous concernent :",
            bullets=bullets,
            sources=[AssistantSource(label="Lire toutes les annonces", to="/annonces")],
            suggestions=["Mon emploi du temps", "Mes notifications", "Mes prochains examens"],
        )

    # Fallback intelligent : recherche transversale dans le portail
    return AssistantResponse(
        answer=(
            "Je peux vous aider à consulter rapidement vos informations ESIH. "
            "Essayez une question précise ou utilisez un raccourci ci-dessous :"
        ),
        bullets=[
            "« Quel est mon prochain cours ? » ou « Y a-t-il des changements d'emploi du temps ? »",
            "« Quelles sont les dernières annonces ? »",
            "« Quand a lieu mon prochain examen ? »",
            "« Trouve les ressources d'algorithmique »",
        ],
        sources=[
            AssistantSource(label="Recherche globale", to=f"/recherche?q={quote(q_raw)}"),
            AssistantSource(label="Emploi du temps", to="/emploi-du-temps"),
            AssistantSource(label="Calendrier", to="/calendrier"),
        ],
        suggestions=[
            "Mon emploi du temps",
            "Mes annonces",
            "Mes prochains examens",
            "Mes notifications",
        ],
    )

