"""
Face Database - SQLite database for storing face embeddings.
"""

import json
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np
from loguru import logger


@dataclass
class FaceRecord:
    """Face record in database."""
    id: int
    name: str
    embedding: np.ndarray
    created_at: str
    updated_at: str
    image_path: Optional[str] = None
    camera_id: Optional[str] = None
    notes: Optional[str] = None


class FaceDatabase:
    """SQLite database for face recognition."""
    
    TABLE_NAME = "faces"
    
    def __init__(self, db_path: str = "data/faces.db"):
        """
        Initialize face database.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self._ensure_directory()
        self._init_database()
    
    def _ensure_directory(self) -> None:
        """Create database directory if not exists."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self) -> None:
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                CREATE TABLE IF NOT EXISTS {self.TABLE_NAME} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    image_path TEXT,
                    camera_id TEXT,
                    notes TEXT
                )
            ''')
            
            # Create index on name for faster lookups
            cursor.execute(f'''
                CREATE INDEX IF NOT EXISTS idx_name 
                ON {self.TABLE_NAME}(name)
            ''')
            
            conn.commit()
            
            logger.info(f"Face database initialized at: {self.db_path}")
    
    def add_face(
        self,
        name: str,
        embedding: np.ndarray,
        image_path: Optional[str] = None,
        camera_id: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Optional[int]:
        """
        Add a new face to the database.
        
        Args:
            name: Person's name
            embedding: Face embedding (128-dimensional numpy array)
            image_path: Optional path to face image
            camera_id: Optional camera ID where face was captured
            notes: Optional notes
            
        Returns:
            ID of inserted record or None on failure
        """
        try:
            # Convert embedding to bytes for storage
            embedding_bytes = embedding.tobytes()
            
            now = datetime.now().isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'''
                    INSERT INTO {self.TABLE_NAME} 
                    (name, embedding, created_at, updated_at, image_path, camera_id, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (name, embedding_bytes, now, now, image_path, camera_id, notes))
                
                conn.commit()
                face_id = cursor.lastrowid
                
                logger.info(f"Added face: {name} (ID: {face_id})")
                return face_id
                
        except Exception as e:
            logger.error(f"Failed to add face: {e}")
            return None
    
    def update_face(
        self,
        face_id: int,
        name: Optional[str] = None,
        embedding: Optional[np.ndarray] = None,
        notes: Optional[str] = None
    ) -> bool:
        """
        Update an existing face record.
        
        Args:
            face_id: Face record ID
            name: New name (optional)
            embedding: New embedding (optional)
            notes: New notes (optional)
            
        Returns:
            True on success
        """
        try:
            updates = []
            params = []
            
            if name is not None:
                updates.append("name = ?")
                params.append(name)
            
            if embedding is not None:
                updates.append("embedding = ?")
                params.append(embedding.tobytes())
            
            if notes is not None:
                updates.append("notes = ?")
                params.append(notes)
            
            if not updates:
                return True
            
            updates.append("updated_at = ?")
            params.append(datetime.now().isoformat())
            
            params.append(face_id)
            
            query = f'''
                UPDATE {self.TABLE_NAME}
                SET {", ".join(updates)}
                WHERE id = ?
            '''
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"Updated face ID: {face_id}")
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Failed to update face: {e}")
            return False
    
    def delete_face(self, face_id: int) -> bool:
        """
        Delete a face record.
        
        Args:
            face_id: Face record ID
            
        Returns:
            True on success
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'DELETE FROM {self.TABLE_NAME} WHERE id = ?',
                    (face_id,)
                )
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"Deleted face ID: {face_id}")
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Failed to delete face: {e}")
            return False
    
    def get_face_by_id(self, face_id: int) -> Optional[FaceRecord]:
        """
        Get face record by ID.
        
        Args:
            face_id: Face record ID
            
        Returns:
            FaceRecord or None
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'SELECT * FROM {self.TABLE_NAME} WHERE id = ?',
                    (face_id,)
                )
                row = cursor.fetchone()
                
                if row:
                    return self._row_to_face_record(row)
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get face: {e}")
            return None
    
    def get_face_by_name(self, name: str) -> list[FaceRecord]:
        """
        Get all faces with the given name.
        
        Args:
            name: Person's name
            
        Returns:
            List of FaceRecord
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'SELECT * FROM {self.TABLE_NAME} WHERE name = ? ORDER BY created_at DESC',
                    (name,)
                )
                
                return [self._row_to_face_record(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Failed to get faces by name: {e}")
            return []
    
    def get_all_faces(self) -> list[FaceRecord]:
        """
        Get all face records.
        
        Returns:
            List of FaceRecord
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'SELECT * FROM {self.TABLE_NAME} ORDER BY created_at DESC')
                
                return [self._row_to_face_record(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Failed to get all faces: {e}")
            return []
    
    def get_all_embeddings(self) -> tuple[list[np.ndarray], list[str]]:
        """
        Get all embeddings and names for face recognition.
        
        Returns:
            Tuple of (embeddings list, names list)
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'SELECT name, embedding FROM {self.TABLE_NAME}')
                
                embeddings = []
                names = []
                
                for row in cursor.fetchall():
                    embedding = np.frombuffer(row["embedding"], dtype=np.float32)
                    embeddings.append(embedding)
                    names.append(row["name"])
                
                return embeddings, names
                
        except Exception as e:
            logger.error(f"Failed to get embeddings: {e}")
            return [], []
    
    def search_faces(self, query: str, limit: int = 10) -> list[FaceRecord]:
        """
        Search faces by name.
        
        Args:
            query: Search query
            limit: Maximum results
            
        Returns:
            List of FaceRecord
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'''
                    SELECT * FROM {self.TABLE_NAME} 
                    WHERE name LIKE ? 
                    ORDER BY created_at DESC 
                    LIMIT ?
                    ''',
                    (f"%{query}%", limit)
                )
                
                return [self._row_to_face_record(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Failed to search faces: {e}")
            return []
    
    def get_face_count(self) -> int:
        """
        Get total number of faces in database.
        
        Returns:
            Face count
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'SELECT COUNT(*) FROM {self.TABLE_NAME}')
                return cursor.fetchone()[0]
                
        except Exception as e:
            logger.error(f"Failed to get face count: {e}")
            return 0
    
    def get_unique_names(self) -> list[str]:
        """
        Get list of unique names in database.
        
        Returns:
            List of unique names
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'SELECT DISTINCT name FROM {self.TABLE_NAME} ORDER BY name'
                )
                return [row[0] for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Failed to get unique names: {e}")
            return []
    
    def delete_person(self, name: str) -> int:
        """
        Delete all faces with the given name.
        
        Args:
            name: Person's name
            
        Returns:
            Number of deleted records
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f'DELETE FROM {self.TABLE_NAME} WHERE name = ?',
                    (name,)
                )
                conn.commit()
                
                deleted = cursor.rowcount
                logger.info(f"Deleted {deleted} faces for name: {name}")
                return deleted
                
        except Exception as e:
            logger.error(f"Failed to delete person: {e}")
            return 0
    
    def _row_to_face_record(self, row: sqlite3.Row) -> FaceRecord:
        """Convert database row to FaceRecord."""
        return FaceRecord(
            id=row["id"],
            name=row["name"],
            embedding=np.frombuffer(row["embedding"], dtype=np.float32),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            image_path=row["image_path"],
            camera_id=row["camera_id"],
            notes=row["notes"]
        )
    
    def close(self) -> None:
        """Close database connection (no-op for SQLite)."""
        pass
    
    def backup(self, backup_path: str) -> bool:
        """
        Backup database to file.
        
        Args:
            backup_path: Path to backup file
            
        Returns:
            True on success
        """
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            logger.info(f"Database backed up to: {backup_path}")
            return True
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return False


# Singleton instance
_database: Optional[FaceDatabase] = None


def get_face_database(db_path: str = "data/faces.db") -> FaceDatabase:
    """Get singleton face database instance."""
    global _database
    if _database is None:
        _database = FaceDatabase(db_path)
    return _database
