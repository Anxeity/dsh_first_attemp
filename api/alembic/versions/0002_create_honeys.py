"""Создание таблицы honeys + сид (данные из web/src/lib/content.ts).

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Сид: 4 сорта — дословно из web/src/lib/content.ts (массив honeys).
# Это единственная точка правды для цен/сортов при развёртывании;
# смена цен — новая дата-миграция.
SEED_HONEYS = [
    {
        "id": "linden",
        "name": "Липовый",
        "origin": "с липовых бров, май",
        "description": "Янтарный, с ароматом липового цвета и мягким послевкусием. Тот самый мёд, который пьют с чаем с детства.",
        "price_500": 550,
        "price_1000": 990,
        "color": "#f5b301",
        "badge": "Хит",
    },
    {
        "id": "acacia",
        "name": "Акациевый",
        "origin": "с белой акации, апрель",
        "description": "Лёгкий, светлый, почти прозрачный. Медленно кристаллизуется — долго остаётся жидким и нежным.",
        "price_500": 590,
        "price_1000": 1050,
        "color": "#ffd97d",
        "badge": None,
    },
    {
        "id": "buckwheat",
        "name": "Гречишный",
        "origin": "с гречишных полей, август",
        "description": "Тёмный, насыщенный, с карамельной горчинкой. Богат минералами — для тех, кто любит характер.",
        "price_500": 490,
        "price_1000": 870,
        "color": "#8a5a2b",
        "badge": None,
    },
    {
        "id": "pine",
        "name": "Сосновый",
        "origin": "с соснового бора, июль",
        "description": "Сборный бор: сосна, мох, хвоя. Тёплый, густой, с лёгкой смолистой нотой в аромате.",
        "price_500": 420,
        "price_1000": 740,
        "color": "#c98a2b",
        "badge": None,
    },
]


def upgrade() -> None:
    op.create_table(
        "honeys",
        sa.Column("id", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("origin", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("price_500", sa.Integer(), nullable=False),
        sa.Column("price_1000", sa.Integer(), nullable=False),
        sa.Column("color", sa.String(length=7), nullable=False),
        sa.Column("badge", sa.String(length=50), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    honeys = sa.table(
        "honeys",
        sa.column("id", sa.String),
        sa.column("name", sa.String),
        sa.column("origin", sa.String),
        sa.column("description", sa.Text),
        sa.column("price_500", sa.Integer),
        sa.column("price_1000", sa.Integer),
        sa.column("color", sa.String),
        sa.column("badge", sa.String),
    )
    op.bulk_insert(honeys, SEED_HONEYS)


def downgrade() -> None:
    op.drop_table("honeys")