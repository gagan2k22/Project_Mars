"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
GAP 2 FIX: Global Soft Delete Query Enforcement

This module provides a base query class that automatically filters out soft-deleted records.
This prevents the need for manual .filter(deleted_at == None) in every query.

Usage:
    from app.database.base_query import SoftDeleteQuery
    
    # In models:
    class MyModel(Base):
        __tablename__ = 'my_table'
        query_class = SoftDeleteQuery
        deleted_at = Column(DateTime, nullable=True)
"""

from sqlalchemy.orm import Query
from datetime import datetime


class SoftDeleteQuery(Query):
    """
    Custom Query class that automatically excludes soft-deleted records.
    
    This ensures that all queries using this class will automatically
    filter out records where deleted_at IS NOT NULL, unless explicitly
    overridden with include_deleted().
    """
    
    def __new__(cls, *args, **kwargs):
        if args and hasattr(args[0], '__mapper__'):
            # Check if the model has a deleted_at column
            mapper = args[0].__mapper__
            if 'deleted_at' in [col.name for col in mapper.columns]:
                obj = super(SoftDeleteQuery, cls).__new__(cls)
                obj._include_deleted = False
                return obj
        return super(SoftDeleteQuery, cls).__new__(cls)
    
    def __init__(self, *args, **kwargs):
        super(SoftDeleteQuery, self).__init__(*args, **kwargs)
        self._include_deleted = False
    
    def _apply_soft_delete_filter(self):
        """Apply the soft delete filter if not already applied"""
        if hasattr(self, '_include_deleted') and not self._include_deleted:
            # Get the model class
            for entity in self.column_descriptions:
                model = entity['type']
                if hasattr(model, 'deleted_at'):
                    return self.filter(model.deleted_at == None)
        return self
    
    def include_deleted(self):
        """
        Explicitly include soft-deleted records in this query.
        
        Usage:
            db.query(MyModel).include_deleted().all()
        """
        self._include_deleted = True
        return self
    
    def only_deleted(self):
        """
        Return only soft-deleted records.
        
        Usage:
            db.query(MyModel).only_deleted().all()
        """
        for entity in self.column_descriptions:
            model = entity['type']
            if hasattr(model, 'deleted_at'):
                return self.filter(model.deleted_at != None)
        return self
    
    def all(self):
        """Override all() to apply soft delete filter"""
        return self._apply_soft_delete_filter().all() if not self._include_deleted else super(SoftDeleteQuery, self).all()
    
    def first(self):
        """Override first() to apply soft delete filter"""
        return self._apply_soft_delete_filter().first() if not self._include_deleted else super(SoftDeleteQuery, self).first()
    
    def one(self):
        """Override one() to apply soft delete filter"""
        return self._apply_soft_delete_filter().one() if not self._include_deleted else super(SoftDeleteQuery, self).one()
    
    def one_or_none(self):
        """Override one_or_none() to apply soft delete filter"""
        return self._apply_soft_delete_filter().one_or_none() if not self._include_deleted else super(SoftDeleteQuery, self).one_or_none()


def soft_delete(db_session, model_instance, deleted_by_user_id=None):
    """
    Soft delete a model instance.
    
    Args:
        db_session: SQLAlchemy session
        model_instance: The model instance to soft delete
        deleted_by_user_id: Optional user ID who performed the deletion
    
    Returns:
        The soft-deleted instance
    """
    if hasattr(model_instance, 'deleted_at'):
        model_instance.deleted_at = datetime.now()
        if hasattr(model_instance, 'deleted_by') and deleted_by_user_id:
            model_instance.deleted_by = deleted_by_user_id
        db_session.add(model_instance)
        db_session.flush()
    return model_instance


def restore_soft_deleted(db_session, model_instance):
    """
    Restore a soft-deleted model instance.
    
    Args:
        db_session: SQLAlchemy session
        model_instance: The model instance to restore
    
    Returns:
        The restored instance
    """
    if hasattr(model_instance, 'deleted_at'):
        model_instance.deleted_at = None
        if hasattr(model_instance, 'deleted_by'):
            model_instance.deleted_by = None
        db_session.add(model_instance)
        db_session.flush()
    return model_instance
