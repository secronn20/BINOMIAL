
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    ForeignKey,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.engine import make_url
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
)

from .distributions import REGISTRY


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Distribution(Base):
    __tablename__ = "distribution"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    category: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(Text)
    formula: Mapped[str] = mapped_column(Text)


class CalculationHistory(Base):
    __tablename__ = "calculation_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    distribution_id: Mapped[int] = mapped_column(
        ForeignKey("distribution.id")
    )
    parameters: Mapped[str] = mapped_column(Text)
    probability_type: Mapped[str] = mapped_column(String(10))
    result: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(default=now)

    distribution: Mapped[Distribution] = relationship()
    ai_results: Mapped[list["AIResult"]] = relationship(
        cascade="all, delete-orphan"
    )


class SimulationHistory(Base):
    __tablename__ = "simulation_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    distribution_id: Mapped[int] = mapped_column(
        ForeignKey("distribution.id")
    )
    parameters: Mapped[str] = mapped_column(Text)
    simulation_count: Mapped[int]
    theoretical_result: Mapped[float]
    empirical_result: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(default=now)


class AIResult(Base):
    __tablename__ = "ai_result"

    id: Mapped[int] = mapped_column(primary_key=True)
    calculation_id: Mapped[int | None] = mapped_column(
        ForeignKey("calculation_history.id")
    )
    summary: Mapped[str | None] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)
    case_study: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now)


def key_of(parameters, query):
    return json.dumps(
        {"parameters": parameters, "query": query},
        sort_keys=True
    )


def init_db(url):
    # Normalisasi URL PostgreSQL dari penyedia hosting
    if url.startswith("postgres://"):
        url = url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )
    elif url.startswith("postgresql://"):
        url = url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    db_url = make_url(url)

    # Pengaturan khusus SQLite untuk lokal
    if db_url.drivername.startswith("sqlite"):
        if db_url.database and db_url.database != ":memory:":
            Path(db_url.database).parent.mkdir(
                parents=True,
                exist_ok=True
            )

        engine = create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True
        )

        event.listen(
            engine,
            "connect",
            lambda conn, _: conn.execute(
                "PRAGMA foreign_keys=ON"
            )
        )

    else:
        # PostgreSQL untuk Vercel / Neon
        engine = create_engine(
            db_url,
            pool_pre_ping=True,
            pool_recycle=300
        )

    # Membuat tabel jika belum tersedia
    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        expire_on_commit=False
    )

    # Memasukkan daftar distribusi awal
    with Session.begin() as s:
        have = {
            d.name for d in s.query(Distribution).all()
        }

        for d in REGISTRY.values():
            if d.id not in have:
                s.add(
                    Distribution(
                        name=d.id,
                        category=d.category,
                        description=d.short,
                        formula=d.pdf_latex
                    )
                )

    return Session
