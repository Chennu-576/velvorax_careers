"""Add location foreign keys to candidate profiles

Revision ID: c1d2e3f4a5b6
Revises: b7e12f45c991
Create Date: 2026-11-25

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'c1d2e3f4a5b6'
down_revision: Union[str, Sequence[str], None] = 'b7e12f45c991'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('candidate_profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('country_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('state_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('district_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('city_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('mandal_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('postal_code_id', sa.Integer(), nullable=True))

        batch_op.create_index(batch_op.f('ix_candidate_profiles_country_id'), ['country_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_profiles_state_id'), ['state_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_profiles_district_id'), ['district_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_profiles_city_id'), ['city_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_profiles_mandal_id'), ['mandal_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_candidate_profiles_postal_code_id'), ['postal_code_id'], unique=False)

        batch_op.create_foreign_key('fk_candidate_profiles_country_id', 'countries', ['country_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_candidate_profiles_state_id', 'states_provinces', ['state_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_candidate_profiles_district_id', 'districts', ['district_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_candidate_profiles_city_id', 'cities_towns', ['city_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_candidate_profiles_mandal_id', 'mandals_tehsils', ['mandal_id'], ['id'], ondelete='SET NULL')
        batch_op.create_foreign_key('fk_candidate_profiles_postal_code_id', 'postal_codes', ['postal_code_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('candidate_profiles', schema=None) as batch_op:
        batch_op.drop_constraint('fk_candidate_profiles_postal_code_id', type_='foreignkey')
        batch_op.drop_constraint('fk_candidate_profiles_mandal_id', type_='foreignkey')
        batch_op.drop_constraint('fk_candidate_profiles_city_id', type_='foreignkey')
        batch_op.drop_constraint('fk_candidate_profiles_district_id', type_='foreignkey')
        batch_op.drop_constraint('fk_candidate_profiles_state_id', type_='foreignkey')
        batch_op.drop_constraint('fk_candidate_profiles_country_id', type_='foreignkey')

        batch_op.drop_index(batch_op.f('ix_candidate_profiles_postal_code_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_profiles_mandal_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_profiles_city_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_profiles_district_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_profiles_state_id'))
        batch_op.drop_index(batch_op.f('ix_candidate_profiles_country_id'))

        batch_op.drop_column('postal_code_id')
        batch_op.drop_column('mandal_id')
        batch_op.drop_column('city_id')
        batch_op.drop_column('district_id')
        batch_op.drop_column('state_id')
        batch_op.drop_column('country_id')
