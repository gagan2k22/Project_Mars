"""
Add PO Entity Scoping to Users

Revision ID: add_po_entity_scope
Revises: previous
Create Date: 2026-02-07

This migration adds PO entity-based data scoping to the User model.
Users can be restricted to see only data for specific PO entities.
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_po_entity_scope'
down_revision = None  # Update this if you have previous migrations

def upgrade():
    # Add po_entities column to users table
    op.add_column('users', sa.Column('po_entities', sa.Text(), nullable=True))
    
    # Set default for existing admin users to have full access
    op.execute("""
        UPDATE users 
        SET po_entities = '["*"]'
        WHERE id IN (
            SELECT DISTINCT u.id 
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            WHERE r.name = 'ADMIN'
        )
    """)

def downgrade():
    # Remove the column
    op.drop_column('users', 'po_entities')
