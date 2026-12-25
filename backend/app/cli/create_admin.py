"""Création du premier administrateur (ou promotion d'un compte existant), avec 2FA déjà activée.

Un administrateur ne peut se connecter qu'avec la double authentification, et il faut être connecté pour
l'activer depuis le portail : ce script résout ce cas en préparant le compte et son secret TOTP.

Usage (depuis backend/) :
    uv run python -m app.cli.create_admin --email prenom.nom@esih.edu --name "Prénom Nom"

Le mot de passe est demandé au clavier (ou lu dans ARIS_ADMIN_PASSWORD pour un déploiement automatisé).
Le secret 2FA s'affiche une seule fois : l'ajouter aussitôt dans une application d'authentification.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import build_totp_uri, generate_totp_secret, hash_password, validate_password_strength
from app.db.session import AsyncSessionLocal
from app.modules.admin import models as _admin_models  # noqa: F401
from app.modules.announcements import models as _announcements_models  # noqa: F401
from app.modules.audit.service import record_audit
from app.modules.clubs import models as _clubs_models  # noqa: F401
from app.modules.events import models as _events_models  # noqa: F401
from app.modules.notifications import models as _notifications_models  # noqa: F401
from app.modules.resources import models as _resources_models  # noqa: F401
from app.modules.timetable import models as _timetable_models  # noqa: F401
from app.modules.users.models import Profile, Role, RoleName, User, UserStatus


def _read_password(email: str) -> str:
    password = os.environ.get("ARIS_ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Mot de passe de l'administrateur : ")
        if password != getpass.getpass("Confirmez le mot de passe : "):
            raise SystemExit("Les deux mots de passe ne correspondent pas.")
    try:
        validate_password_strength(password, email)
    except ValueError as exc:
        raise SystemExit(f"Mot de passe refusé : {exc}") from None
    return password


async def create_admin(email: str, name: str, password: str | None) -> tuple[User, str, bool]:
    """Crée ou promeut l'administrateur. Retourne (utilisateur, secret TOTP, créé ?)."""
    email = email.strip().lower()
    domain = email.rsplit("@", 1)[-1]
    if domain not in get_settings().allowed_domain_list:
        raise SystemExit(f"Adresse refusée : le domaine « {domain} » n'est pas autorisé.")

    async with AsyncSessionLocal() as db:
        admin_role = (await db.execute(select(Role).where(Role.name == RoleName.ADMIN.value))).scalar_one_or_none()
        if admin_role is None:
            admin_role = Role(name=RoleName.ADMIN.value, description="Administrateur")
            db.add(admin_role)
            await db.flush()

        user = (
            await db.execute(select(User).options(selectinload(User.roles)).where(User.email == email))
        ).scalar_one_or_none()
        created = user is None
        secret = generate_totp_secret()
        if created:
            if password is None:
                password = _read_password(email)
            user = User(
                email=email,
                password_hash=hash_password(password),
                status=UserStatus.ACTIVE.value,
                roles=[admin_role],
            )
            user.profile = Profile(display_name=name.strip() or email.split("@")[0])
            db.add(user)
        elif admin_role not in user.roles:
            user.roles.append(admin_role)
        user.totp_secret = secret
        user.totp_enabled = True
        await db.flush()
        await record_audit(
            db,
            action="admin.bootstrap_created" if created else "admin.bootstrap_promoted",
            target_type="user",
            target_id=user.id,
            details={"source": "cli.create_admin"},
        )
        await db.commit()
        return user, secret, created


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Créer le premier administrateur du portail (2FA incluse).")
    parser.add_argument("--email", required=True, help="Adresse institutionnelle de l'administrateur")
    parser.add_argument("--name", default="", help="Nom affiché")
    args = parser.parse_args(argv)

    user, secret, created = asyncio.run(create_admin(args.email, args.name, None))
    print("Compte administrateur " + ("créé" if created else "existant promu administrateur") + f" : {user.email}")
    print("\nDouble authentification activée. Ajoutez ce compte dans votre application d'authentification")
    print("(Google Authenticator, Aegis, 2FAS…) avec le lien ou la clé ci-dessous. Ils ne seront plus affichés.\n")
    print(f"  Lien  : {build_totp_uri(secret, user.email)}")
    print(f"  Clé   : {secret}\n")
    print("Connexion : adresse, mot de passe et code à 6 chiffres de l'application.")


if __name__ == "__main__":
    sys.exit(main())
