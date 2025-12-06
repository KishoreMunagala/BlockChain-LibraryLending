"""
Database models for Library Blockchain System
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class User:
    """User model for database"""
    user_id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    registration_date: Optional[datetime] = None
    status: str = "active"  # active, suspended, inactive
    total_books_borrowed: int = 0
    total_fines_paid: float = 0.0
    notes: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary"""
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "registration_date": self.registration_date.isoformat() if self.registration_date else None,
            "status": self.status,
            "total_books_borrowed": self.total_books_borrowed,
            "total_fines_paid": self.total_fines_paid,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """Create user from dictionary"""
        registration_date = None
        if data.get("registration_date"):
            if isinstance(data["registration_date"], str):
                registration_date = datetime.fromisoformat(data["registration_date"])
            else:
                registration_date = data["registration_date"]
        
        return cls(
            user_id=data["user_id"],
            name=data["name"],
            email=data.get("email"),
            phone=data.get("phone"),
            registration_date=registration_date,
            status=data.get("status", "active"),
            total_books_borrowed=data.get("total_books_borrowed", 0),
            total_fines_paid=data.get("total_fines_paid", 0.0),
            notes=data.get("notes")
        )

