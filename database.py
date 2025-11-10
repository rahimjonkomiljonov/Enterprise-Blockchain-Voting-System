"""
Database models and persistence layer for Enterprise Voting System
"""
import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, scoped_session
from sqlalchemy.pool import StaticPool
import json

Base = declarative_base()

# --- Database Models ---

class User(Base):
    """User model for authentication and authorization"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    voter_id = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(255))
    role = Column(String(50), default='voter')  # 'admin' or 'voter'
    created_at = Column(DateTime, default=datetime.datetime.now)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    votes = relationship('VoteDB', back_populates='user')
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'voter_id': self.voter_id,
            'full_name': self.full_name,
            'role': self.role,
            'created_at': str(self.created_at),
            'is_active': self.is_active
        }


class Election(Base):
    """Election model to support multiple concurrent elections"""
    __tablename__ = 'elections'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(String(50), default='draft')  # 'draft', 'active', 'closed', 'archived'
    difficulty = Column(Integer, default=3)
    created_by = Column(String(255))
    created_at = Column(DateTime, default=datetime.datetime.now)
    
    # Relationships
    candidates = relationship('Candidate', back_populates='election', cascade='all, delete-orphan')
    blocks = relationship('BlockDB', back_populates='election', cascade='all, delete-orphan')
    votes = relationship('VoteDB', back_populates='election', cascade='all, delete-orphan')
    
    def is_active(self):
        """Check if election is currently active"""
        now = datetime.datetime.now()
        return (self.status == 'active' and 
                self.start_time <= now <= self.end_time)
    
    def can_vote(self):
        """Check if voting is allowed"""
        return self.is_active()
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'start_time': str(self.start_time),
            'end_time': str(self.end_time),
            'status': self.status,
            'difficulty': self.difficulty,
            'created_by': self.created_by,
            'created_at': str(self.created_at)
        }


class Candidate(Base):
    """Candidate model linked to elections"""
    __tablename__ = 'candidates'
    
    id = Column(Integer, primary_key=True)
    candidate_id = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    party = Column(String(255))
    description = Column(Text)
    election_id = Column(Integer, ForeignKey('elections.id'), nullable=False)
    order = Column(Integer, default=0)
    
    # Relationships
    election = relationship('Election', back_populates='candidates')
    
    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'name': self.name,
            'party': self.party,
            'description': self.description,
            'election_id': self.election_id,
            'order': self.order
        }


class VoteDB(Base):
    """Vote model for database persistence"""
    __tablename__ = 'votes'
    
    id = Column(Integer, primary_key=True)
    voter_id = Column(String(64), ForeignKey('users.voter_id'), nullable=False, index=True)
    candidate_id = Column(String(50), nullable=False, index=True)
    election_id = Column(Integer, ForeignKey('elections.id'), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.now, nullable=False)
    block_id = Column(Integer, ForeignKey('blocks.id'), nullable=True)
    is_pending = Column(Boolean, default=True)
    
    # Relationships
    user = relationship('User', back_populates='votes')
    election = relationship('Election', back_populates='votes')
    block = relationship('BlockDB', back_populates='votes')
    
    def to_dict(self):
        return {
            'voter_id': self.voter_id,
            'candidate_id': self.candidate_id,
            'election_id': self.election_id,
            'timestamp': str(self.timestamp),
            'is_pending': self.is_pending
        }


class BlockDB(Base):
    """Block model for blockchain persistence"""
    __tablename__ = 'blocks'
    
    id = Column(Integer, primary_key=True)
    block_number = Column(Integer, nullable=False, index=True)
    election_id = Column(Integer, ForeignKey('elections.id'), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.now, nullable=False)
    previous_hash = Column(String(64), nullable=False)
    block_hash = Column(String(64), nullable=False, index=True)
    proof = Column(Integer, nullable=False)
    vote_count = Column(Integer, default=0)
    
    # Relationships
    election = relationship('Election', back_populates='blocks')
    votes = relationship('VoteDB', back_populates='block')
    
    def to_dict(self):
        return {
            'id': self.id,
            'block_number': self.block_number,
            'election_id': self.election_id,
            'timestamp': str(self.timestamp),
            'previous_hash': self.previous_hash,
            'block_hash': self.block_hash,
            'proof': self.proof,
            'vote_count': self.vote_count
        }


class AuditLog(Base):
    """Audit log for tracking all system actions"""
    __tablename__ = 'audit_logs'
    
    id = Column(Integer, primary_key=True)
    user_email = Column(String(255), index=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    resource_id = Column(Integer)
    details = Column(JSON)
    ip_address = Column(String(50))
    timestamp = Column(DateTime, default=datetime.datetime.now, nullable=False, index=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_email': self.user_email,
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'details': self.details,
            'timestamp': str(self.timestamp)
        }


# --- Database Manager ---

class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, database_url='sqlite:///voting_system.db'):
        """Initialize database connection"""
        # For SQLite, use check_same_thread=False for Streamlit compatibility
        if database_url.startswith('sqlite'):
            self.engine = create_engine(
                database_url,
                connect_args={'check_same_thread': False},
                poolclass=StaticPool
            )
        else:
            self.engine = create_engine(database_url)
        
        # Create all tables
        Base.metadata.create_all(self.engine)
        
        # Create session factory
        session_factory = sessionmaker(bind=self.engine)
        self.Session = scoped_session(session_factory)
    
    def get_session(self):
        """Get a new database session"""
        return self.Session()
    
    def close_session(self, session):
        """Close a database session"""
        session.close()
    
    def create_user(self, email, voter_id, full_name=None, role='voter'):
        """Create a new user"""
        session = self.get_session()
        try:
            user = User(
                email=email,
                voter_id=voter_id,
                full_name=full_name,
                role=role
            )
            session.add(user)
            session.commit()
            return user
        except Exception as e:
            session.rollback()
            raise e
        finally:
            self.close_session(session)
    
    def get_user_by_email(self, email):
        """Get user by email"""
        session = self.get_session()
        try:
            return session.query(User).filter_by(email=email).first()
        finally:
            self.close_session(session)
    
    def get_user_by_voter_id(self, voter_id):
        """Get user by voter ID"""
        session = self.get_session()
        try:
            return session.query(User).filter_by(voter_id=voter_id).first()
        finally:
            self.close_session(session)
    
    def create_election(self, title, description, start_time, end_time, 
                       created_by, difficulty=3):
        """Create a new election"""
        session = self.get_session()
        try:
            election = Election(
                title=title,
                description=description,
                start_time=start_time,
                end_time=end_time,
                created_by=created_by,
                difficulty=difficulty,
                status='draft'
            )
            session.add(election)
            session.commit()
            session.refresh(election)
            return election
        except Exception as e:
            session.rollback()
            raise e
        finally:
            self.close_session(session)
    
    def get_all_elections(self):
        """Get all elections"""
        session = self.get_session()
        try:
            return session.query(Election).order_by(Election.created_at.desc()).all()
        finally:
            self.close_session(session)
    
    def get_active_elections(self):
        """Get all active elections"""
        session = self.get_session()
        try:
            now = datetime.datetime.now()
            return session.query(Election).filter(
                Election.status == 'active',
                Election.start_time <= now,
                Election.end_time >= now
            ).all()
        finally:
            self.close_session(session)
    
    def get_election_by_id(self, election_id):
        """Get election by ID"""
        session = self.get_session()
        try:
            return session.query(Election).filter_by(id=election_id).first()
        finally:
            self.close_session(session)
    
    def update_election_status(self, election_id, status):
        """Update election status"""
        session = self.get_session()
        try:
            election = session.query(Election).filter_by(id=election_id).first()
            if election:
                election.status = status
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            raise e
        finally:
            self.close_session(session)
    
    def add_candidate(self, election_id, candidate_id, name, party=None, description=None):
        """Add a candidate to an election"""
        session = self.get_session()
        try:
            candidate = Candidate(
                election_id=election_id,
                candidate_id=candidate_id,
                name=name,
                party=party,
                description=description
            )
            session.add(candidate)
            session.commit()
            return candidate
        except Exception as e:
            session.rollback()
            raise e
        finally:
            self.close_session(session)
    
    def get_candidates_by_election(self, election_id):
        """Get all candidates for an election"""
        session = self.get_session()
        try:
            return session.query(Candidate).filter_by(
                election_id=election_id
            ).order_by(Candidate.order).all()
        finally:
            self.close_session(session)
    
    def log_audit(self, user_email, action, resource_type=None, 
                  resource_id=None, details=None):
        """Create an audit log entry"""
        session = self.get_session()
        try:
            log = AuditLog(
                user_email=user_email,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                details=details
            )
            session.add(log)
            session.commit()
        except Exception as e:
            session.rollback()
            # Don't fail the operation if audit logging fails
            print(f"Audit log error: {e}")
        finally:
            self.close_session(session)
