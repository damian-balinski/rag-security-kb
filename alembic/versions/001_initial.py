"""initial tables

Revision ID: 001
Revises: 
Create Date: 2024-01-01
"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

EMBEDDING_DIMENSIONS = 1536

def upgrade() -> None:
    # Enable pgvector extension FIRST
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('source_url', sa.String(1000), nullable=False),
        sa.Column('source_type', sa.String(50), nullable=False),
        sa.Column('raw_content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        'chunks',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('document_id', sa.Integer(), sa.ForeignKey('documents.id'), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('embedding', Vector(EMBEDDING_DIMENSIONS), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    # Index for fast vector similarity search
    op.execute(
        'CREATE INDEX ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)'
    )


def downgrade() -> None:
    op.drop_table('chunks')
    op.drop_table('documents')
    op.execute('DROP EXTENSION IF EXISTS vector')