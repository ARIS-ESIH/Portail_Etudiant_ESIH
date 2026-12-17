from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_email(*, to_email: str, subject: str, body_text: str) -> bool:
    """Envoie un courriel via SMTP si configuré, sinon journalise en local sans bloquer."""
    settings = get_settings()
    if not settings.smtp_host or settings.smtp_host == "localhost":
        logger.info("SMTP local non configuré — courriel simulé pour %s (%s)", to_email, subject)
        return False

    msg = EmailMessage()
    msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
        return True
    except OSError:
        logger.exception("Échec d'envoi SMTP vers %s", to_email)
        return False


def send_verification_email(to_email: str, raw_token: str) -> bool:
    settings = get_settings()
    link = f"{settings.frontend_base_url.rstrip('/')}/verifier-email?token={raw_token}"
    body = (
        "Bonjour,\n\n"
        "Merci de votre inscription sur le Portail Étudiant ESIH.\n"
        f"Veuillez confirmer votre adresse institutionnelle en ouvrant ce lien (valide 24 h) :\n{link}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n"
        "— Équipe ARIS Software & AI · ESIH\n"
    )
    return send_email(
        to_email=to_email,
        subject="Confirmez votre adresse — Portail Étudiant ESIH",
        body_text=body,
    )


def send_password_reset_email(to_email: str, raw_token: str) -> bool:
    settings = get_settings()
    link = f"{settings.frontend_base_url.rstrip('/')}/reinitialiser-mot-de-passe?token={raw_token}"
    body = (
        "Bonjour,\n\n"
        "Une réinitialisation de mot de passe a été demandée pour votre compte Portail Étudiant ESIH.\n"
        f"Utilisez ce lien à usage unique (valide 30 minutes) :\n{link}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, aucune action n'est requise.\n"
        "— Équipe ARIS Software & AI · ESIH\n"
    )
    return send_email(
        to_email=to_email,
        subject="Réinitialisation de mot de passe — Portail Étudiant ESIH",
        body_text=body,
    )

