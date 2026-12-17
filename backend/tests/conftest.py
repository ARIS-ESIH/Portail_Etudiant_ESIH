from __future__ import annotations

from collections.abc import AsyncGenerator

import pyotp
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.rate_limit import rate_limiter
from app.core.security import generate_totp_secret, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.modules.admin import models as _admin_models  # noqa: F401
from app.modules.announcements import models as _announcements_models  # noqa: F401
from app.modules.clubs import models as _clubs_models  # noqa: F401
from app.modules.events import models as _events_models  # noqa: F401
from app.modules.notifications import models as _notifications_models  # noqa: F401
from app.modules.resources import models as _resources_models  # noqa: F401
from app.modules.timetable import models as _timetable_models  # noqa: F401
from app.modules.users.models import Profile, Role, RoleName, User, UserStatus


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    rate_limiter.reset()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        for role_name in RoleName:
            session.add(Role(name=role_name.value, description=role_name.value))
        await session.commit()

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    app.dependency_overrides.clear()


async def create_user_with_role(
    db: AsyncSession,
    *,
    email: str,
    password: str = "SuperSecret#2027",
    role_name: RoleName = RoleName.STUDENT,
    status: UserStatus = UserStatus.ACTIVE,
    enable_totp: bool = False,
) -> tuple[User, str | None]:
    from sqlalchemy import select

    role = (await db.execute(select(Role).where(Role.name == role_name.value))).scalar_one()
    secret = generate_totp_secret() if enable_totp else None
    user = User(
        email=email,
        password_hash=hash_password(password),
        status=status.value,
        totp_secret=secret,
        totp_enabled=enable_totp,
        roles=[role],
    )
    user.profile = Profile(display_name=email.split("@")[0].title())
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, secret


def make_totp_code(secret: str) -> str:
    return pyotp.TOTP(secret).now()

