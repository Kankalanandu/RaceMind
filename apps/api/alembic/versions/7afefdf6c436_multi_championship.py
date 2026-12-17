"""multi_championship

Revision ID: 7afefdf6c436
Revises: 1c4b1d530316
Create Date: 2026-09-22 22:23:22.786140

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7afefdf6c436'
down_revision: Union[str, Sequence[str], None] = '1c4b1d530316'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Create entries and entry_drivers tables before referencing them
    op.create_table(
        'entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('championship_id', sa.Integer(), nullable=False),
        sa.Column('season_id', sa.Integer(), nullable=True),
        sa.Column('constructor_id', sa.Integer(), nullable=True),
        sa.Column('entry_number', sa.String(), nullable=True),
        sa.Column('vehicle_class', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source', sa.String(), nullable=False),
        sa.Column('source_id', sa.String(), nullable=True),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_quality_status', sa.Enum('VERIFIED', 'UNVERIFIED', 'SUSPECT', 'MISSING', name='dataqualitystatus'), nullable=False),
        sa.ForeignKeyConstraint(['championship_id'], ['championships.id']),
        sa.ForeignKeyConstraint(['constructor_id'], ['constructors.id']),
        sa.ForeignKeyConstraint(['season_id'], ['seasons.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_entries_id'), 'entries', ['id'], unique=False)
    op.create_index(op.f('ix_entries_source'), 'entries', ['source'], unique=False)
    op.create_index(op.f('ix_entries_source_id'), 'entries', ['source_id'], unique=False)

    op.create_table(
        'entry_drivers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('entry_id', sa.Integer(), nullable=False),
        sa.Column('driver_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['driver_id'], ['drivers.id']),
        sa.ForeignKeyConstraint(['entry_id'], ['entries.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_entry_drivers_id'), 'entry_drivers', ['id'], unique=False)

    # 2. Add configuration and capabilities columns to championships & data_sources
    with op.batch_alter_table('championships', schema=None) as batch_op:
        batch_op.add_column(sa.Column('configuration', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('capabilities', sa.JSON(), nullable=True))

    with op.batch_alter_table('data_sources', schema=None) as batch_op:
        batch_op.add_column(sa.Column('capabilities', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('supported_championships', sa.JSON(), nullable=True))

    # 3. Link entry_id on telemetry, laps, pit_stops, stints, strategy_events, race_results
    with op.batch_alter_table('laps', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.create_index(batch_op.f('ix_laps_entry_id'), ['entry_id'], unique=False)
        batch_op.create_foreign_key('fk_laps_entry_id', 'entries', ['entry_id'], ['id'])

    with op.batch_alter_table('pit_stops', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.create_index(batch_op.f('ix_pit_stops_entry_id'), ['entry_id'], unique=False)
        batch_op.create_foreign_key('fk_pit_stops_entry_id', 'entries', ['entry_id'], ['id'])

    with op.batch_alter_table('race_results', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.alter_column('constructor_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.create_foreign_key('fk_race_results_entry_id', 'entries', ['entry_id'], ['id'])

    with op.batch_alter_table('seasons', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_seasons_year'))
        batch_op.create_index(batch_op.f('ix_seasons_year'), ['year'], unique=False)
        batch_op.create_unique_constraint('uq_season_champ_year', ['championship_id', 'year'])

    with op.batch_alter_table('stints', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.create_index(batch_op.f('ix_stints_entry_id'), ['entry_id'], unique=False)
        batch_op.create_foreign_key('fk_stints_entry_id', 'entries', ['entry_id'], ['id'])

    with op.batch_alter_table('strategy_events', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_strategy_events_entry_id'), ['entry_id'], unique=False)
        batch_op.create_foreign_key('fk_strategy_events_entry_id', 'entries', ['entry_id'], ['id'])

    with op.batch_alter_table('telemetry', schema=None) as batch_op:
        batch_op.add_column(sa.Column('entry_id', sa.Integer(), nullable=True))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=True)
        batch_op.create_foreign_key('fk_telemetry_entry_id', 'entries', ['entry_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('telemetry', schema=None) as batch_op:
        batch_op.drop_constraint('fk_telemetry_entry_id', type_='foreignkey')
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('strategy_events', schema=None) as batch_op:
        batch_op.drop_constraint('fk_strategy_events_entry_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_strategy_events_entry_id'))
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('stints', schema=None) as batch_op:
        batch_op.drop_constraint('fk_stints_entry_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_stints_entry_id'))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('seasons', schema=None) as batch_op:
        batch_op.drop_constraint('uq_season_champ_year', type_='unique')
        batch_op.drop_index(batch_op.f('ix_seasons_year'))
        batch_op.create_index(batch_op.f('ix_seasons_year'), ['year'], unique=1)

    with op.batch_alter_table('race_results', schema=None) as batch_op:
        batch_op.drop_constraint('fk_race_results_entry_id', type_='foreignkey')
        batch_op.alter_column('constructor_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('pit_stops', schema=None) as batch_op:
        batch_op.drop_constraint('fk_pit_stops_entry_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_pit_stops_entry_id'))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('laps', schema=None) as batch_op:
        batch_op.drop_constraint('fk_laps_entry_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_laps_entry_id'))
        batch_op.alter_column('driver_id', existing_type=sa.INTEGER(), nullable=False)
        batch_op.drop_column('entry_id')

    with op.batch_alter_table('data_sources', schema=None) as batch_op:
        batch_op.drop_column('supported_championships')
        batch_op.drop_column('capabilities')

    with op.batch_alter_table('championships', schema=None) as batch_op:
        batch_op.drop_column('capabilities')
        batch_op.drop_column('configuration')

    op.drop_index(op.f('ix_entry_drivers_id'), table_name='entry_drivers')
    op.drop_table('entry_drivers')

    op.drop_index(op.f('ix_entries_source_id'), table_name='entries')
    op.drop_index(op.f('ix_entries_source'), table_name='entries')
    op.drop_index(op.f('ix_entries_id'), table_name='entries')
    op.drop_table('entries')
