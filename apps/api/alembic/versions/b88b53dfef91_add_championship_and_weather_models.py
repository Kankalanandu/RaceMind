"""Add championship, weather_observations, and strategy_events tables

Revision ID: b88b53dfef91
Revises: a77a42cbed86
Create Date: 2026-09-22 17:15:00.000000

"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = 'b88b53dfef91'
down_revision: Union[str, Sequence[str], None] = 'a77a42cbed86'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create championships
    op.create_table(
        'championships',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('short_name', sa.String(), nullable=True),
        sa.Column('category', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('source_id', sa.String(), nullable=True),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_quality_status', sa.Enum('VERIFIED', 'UNVERIFIED', 'SUSPECT', 'MISSING', name='dataqualitystatus'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_championships_id'), 'championships', ['id'], unique=False)
    op.create_index(op.f('ix_championships_name'), 'championships', ['name'], unique=True)
    op.create_index(op.f('ix_championships_source'), 'championships', ['source'], unique=False)
    op.create_index(op.f('ix_championships_source_id'), 'championships', ['source_id'], unique=False)

    # 2. Add championship_id to seasons
    with op.batch_alter_table('seasons') as batch_op:
        batch_op.add_column(sa.Column('championship_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key('fk_seasons_championship_id', 'championships', ['championship_id'], ['id'])

    # 3. Create weather_observations
    op.create_table(
        'weather_observations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('air_temperature', sa.Float(), nullable=True),
        sa.Column('track_temperature', sa.Float(), nullable=True),
        sa.Column('humidity', sa.Float(), nullable=True),
        sa.Column('pressure', sa.Float(), nullable=True),
        sa.Column('wind_speed', sa.Float(), nullable=True),
        sa.Column('wind_direction', sa.Integer(), nullable=True),
        sa.Column('rainfall', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('source_id', sa.String(), nullable=True),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_quality_status', sa.Enum('VERIFIED', 'UNVERIFIED', 'SUSPECT', 'MISSING', name='dataqualitystatus'), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id', 'timestamp', name='uq_weather_session_time')
    )
    op.create_index(op.f('ix_weather_observations_id'), 'weather_observations', ['id'], unique=False)
    op.create_index(op.f('ix_weather_observations_session_id'), 'weather_observations', ['session_id'], unique=False)
    op.create_index('idx_weather_session_time', 'weather_observations', ['session_id', 'timestamp'], unique=False)

    # 4. Create strategy_events
    op.create_table(
        'strategy_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('driver_id', sa.Integer(), nullable=True),
        sa.Column('lap_number', sa.Integer(), nullable=True),
        sa.Column('event_type', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('loss_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('source_id', sa.String(), nullable=True),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_quality_status', sa.Enum('VERIFIED', 'UNVERIFIED', 'SUSPECT', 'MISSING', name='dataqualitystatus'), nullable=False),
        sa.ForeignKeyConstraint(['driver_id'], ['drivers.id']),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_strategy_events_id'), 'strategy_events', ['id'], unique=False)
    op.create_index(op.f('ix_strategy_events_session_id'), 'strategy_events', ['session_id'], unique=False)
    op.create_index(op.f('ix_strategy_events_driver_id'), 'strategy_events', ['driver_id'], unique=False)
    op.create_index('idx_strategy_event_session_lap', 'strategy_events', ['session_id', 'lap_number'], unique=False)


def downgrade() -> None:
    op.drop_table('strategy_events')
    op.drop_table('weather_observations')
    with op.batch_alter_table('seasons') as batch_op:
        batch_op.drop_constraint('fk_seasons_championship_id', type_='foreignkey')
        batch_op.drop_column('championship_id')
    op.drop_table('championships')
