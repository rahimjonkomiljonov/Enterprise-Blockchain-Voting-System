"""
Test suite for Enterprise Blockchain Voting System
Run with: pytest test_voting_system.py -v
"""
import pytest
import datetime
import hashlib
from app_classes import Vote, Block, Blockchain
from database import DatabaseManager, User, Election, Candidate

# Test Database Setup
@pytest.fixture
def db_manager():
    """Create a test database manager with in-memory SQLite"""
    db = DatabaseManager('sqlite:///:memory:')
    yield db
    # Cleanup handled automatically for in-memory database

@pytest.fixture
def test_election(db_manager):
    """Create a test election"""
    election = db_manager.create_election(
        title="Test Election 2025",
        description="Test election for unit tests",
        start_time=datetime.datetime.now() - datetime.timedelta(days=1),
        end_time=datetime.datetime.now() + datetime.timedelta(days=7),
        created_by="test@example.com",
        difficulty=2
    )
    
    # Add test candidates
    db_manager.add_candidate(election.id, "CAND_001", "Alice Johnson", "Party A")
    db_manager.add_candidate(election.id, "CAND_002", "Bob Smith", "Party B")
    db_manager.add_candidate(election.id, "CAND_003", "Carol White", "Independent")
    
    return election

# Vote Class Tests
class TestVoteClass:
    def test_vote_creation(self):
        """Test creating a valid vote"""
        vote = Vote("voter123", "CAND_001", 1)
        assert vote.voter_id == "voter123"
        assert vote.candidate_id == "CAND_001"
        assert vote.election_id == 1
        assert isinstance(vote.timestamp, datetime.datetime)
    
    def test_vote_validation_empty_voter_id(self):
        """Test vote creation fails with empty voter ID"""
        with pytest.raises(ValueError, match="voter_id cannot be empty"):
            Vote("", "CAND_001", 1)
    
    def test_vote_validation_empty_candidate_id(self):
        """Test vote creation fails with empty candidate ID"""
        with pytest.raises(ValueError, match="candidate_id cannot be empty"):
            Vote("voter123", "", 1)
    
    def test_vote_validation_wrong_type(self):
        """Test vote creation fails with wrong type"""
        with pytest.raises(ValueError, match="voter_id must be a string"):
            Vote(123, "CAND_001", 1)
    
    def test_vote_to_dict(self):
        """Test vote serialization to dictionary"""
        vote = Vote("voter123", "CAND_001", 1)
        vote_dict = vote.to_dict()
        
        assert vote_dict["voter_id"] == "voter123"
        assert vote_dict["candidate_id"] == "CAND_001"
        assert vote_dict["election_id"] == 1
        assert "timestamp" in vote_dict

# Block Class Tests
class TestBlockClass:
    def test_genesis_block_creation(self):
        """Test creating a genesis block"""
        block = Block(list_of_votes=[], previous_hash="0", proof=0, block_number=0)
        
        assert block.block_number == 0
        assert block.previous_hash == "0"
        assert block.proof == 0
        assert len(block.list_of_votes) == 0
        assert len(block.block_hash) == 64  # SHA-256 produces 64 hex characters
    
    def test_block_with_votes(self):
        """Test creating a block with votes"""
        votes = [
            Vote("voter1", "CAND_001", 1),
            Vote("voter2", "CAND_002", 1),
        ]
        
        block = Block(
            list_of_votes=votes,
            previous_hash="abc123",
            proof=12345,
            block_number=1
        )
        
        assert len(block.list_of_votes) == 2
        assert block.previous_hash == "abc123"
        assert block.proof == 12345
        assert block.block_number == 1
    
    def test_block_hash_deterministic(self):
        """Test that block hash is deterministic"""
        votes = [Vote("voter1", "CAND_001", 1)]
        timestamp = datetime.datetime.now()
        
        block1 = Block(votes, "prev_hash", 100, timestamp, 1)
        block2 = Block(votes, "prev_hash", 100, timestamp, 1)
        
        assert block1.block_hash == block2.block_hash
    
    def test_block_hash_changes_with_content(self):
        """Test that block hash changes when content changes"""
        votes1 = [Vote("voter1", "CAND_001", 1)]
        votes2 = [Vote("voter2", "CAND_002", 1)]
        
        timestamp = datetime.datetime.now()
        
        block1 = Block(votes1, "prev_hash", 100, timestamp, 1)
        block2 = Block(votes2, "prev_hash", 100, timestamp, 1)
        
        assert block1.block_hash != block2.block_hash

# Database Tests
class TestDatabase:
    def test_create_user(self, db_manager):
        """Test user creation"""
        user = db_manager.create_user(
            email="test@example.com",
            voter_id="VOTER123",
            full_name="Test User",
            role="voter"
        )
        
        # Retrieve the user to avoid detached instance error
        created_user = db_manager.get_user_by_email("test@example.com")
        assert created_user.email == "test@example.com"
        assert created_user.voter_id == "VOTER123"
        assert created_user.role == "voter"
    
    def test_get_user_by_email(self, db_manager):
        """Test retrieving user by email"""
        db_manager.create_user("test@example.com", "VOTER123", "Test User")
        user = db_manager.get_user_by_email("test@example.com")
        
        assert user is not None
        assert user.email == "test@example.com"
    
    def test_create_election(self, db_manager):
        """Test election creation"""
        start_time = datetime.datetime.now()
        end_time = start_time + datetime.timedelta(days=7)
        
        election = db_manager.create_election(
            title="Test Election",
            description="Test Description",
            start_time=start_time,
            end_time=end_time,
            created_by="admin@example.com",
            difficulty=3
        )
        
        assert election.title == "Test Election"
        assert election.difficulty == 3
        assert election.status == "draft"
    
    def test_add_candidates(self, db_manager, test_election):
        """Test adding candidates to election"""
        candidates = db_manager.get_candidates_by_election(test_election.id)
        
        assert len(candidates) == 3
        assert candidates[0].name == "Alice Johnson"
        assert candidates[1].name == "Bob Smith"

# Blockchain Tests
class TestBlockchain:
    def test_blockchain_initialization(self, db_manager, test_election):
        """Test blockchain initialization with genesis block"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        
        assert len(blockchain.chain) == 1
        assert blockchain.chain[0].block_number == 0
        assert blockchain.chain[0].previous_hash == "0"
    
    def test_add_vote_success(self, db_manager, test_election):
        """Test successfully adding a vote"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        
        # Activate the election
        db_manager.update_election_status(test_election.id, 'active')
        
        vote = Vote("voter123", "CAND_001", test_election.id)
        success, message = blockchain.add_vote(
            vote, 
            ["CAND_001", "CAND_002", "CAND_003"],
            "test@example.com"
        )
        
        assert success is True
        assert len(blockchain.pending_votes) == 1
        assert "voter123" in blockchain.registered_voters
    
    def test_add_vote_duplicate(self, db_manager, test_election):
        """Test that duplicate voting is prevented"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        vote1 = Vote("voter123", "CAND_001", test_election.id)
        blockchain.add_vote(vote1, ["CAND_001", "CAND_002"], "test@example.com")
        
        vote2 = Vote("voter123", "CAND_002", test_election.id)
        success, message = blockchain.add_vote(
            vote2, 
            ["CAND_001", "CAND_002"],
            "test@example.com"
        )
        
        assert success is False
        assert "already voted" in message.lower()
    
    def test_add_vote_invalid_candidate(self, db_manager, test_election):
        """Test that invalid candidate IDs are rejected"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        vote = Vote("voter123", "INVALID_CAND", test_election.id)
        success, message = blockchain.add_vote(
            vote,
            ["CAND_001", "CAND_002"],
            "test@example.com"
        )
        
        assert success is False
        assert "Invalid candidate" in message
    
    def test_proof_of_work(self, db_manager, test_election):
        """Test proof of work algorithm"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        
        votes = [Vote("voter1", "CAND_001", test_election.id)]
        proof = blockchain.proof_of_work(
            0, votes, "previous_hash", 
            datetime.datetime.now(), 1
        )
        
        # Verify the proof is valid
        assert isinstance(proof, int)
        assert proof >= 0
    
    def test_mine_block(self, db_manager, test_election):
        """Test mining a block with pending votes"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        # Add votes
        vote1 = Vote("voter1", "CAND_001", test_election.id)
        vote2 = Vote("voter2", "CAND_002", test_election.id)
        
        blockchain.add_vote(vote1, ["CAND_001", "CAND_002"], "test@example.com")
        blockchain.add_vote(vote2, ["CAND_001", "CAND_002"], "test@example.com")
        
        # Mine block
        success, message = blockchain.mine_pending_votes("test@example.com")
        
        assert success is True
        assert len(blockchain.chain) == 2  # Genesis + 1 mined block
        assert len(blockchain.pending_votes) == 0
        assert blockchain.chain[1].list_of_votes[0].voter_id in ["voter1", "voter2"]
    
    def test_chain_validation_valid(self, db_manager, test_election):
        """Test validation of a valid blockchain"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        # Add and mine votes
        vote = Vote("voter1", "CAND_001", test_election.id)
        blockchain.add_vote(vote, ["CAND_001", "CAND_002"], "test@example.com")
        blockchain.mine_pending_votes("test@example.com")
        
        is_valid, message = blockchain.is_chain_valid()
        
        assert is_valid is True
        assert "valid" in message.lower()
    
    def test_chain_validation_tampered(self, db_manager, test_election):
        """Test detection of tampered blockchain"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        # Add and mine votes
        vote = Vote("voter1", "CAND_001", test_election.id)
        blockchain.add_vote(vote, ["CAND_001", "CAND_002"], "test@example.com")
        blockchain.mine_pending_votes("test@example.com")
        
        # Tamper with the block
        blockchain.chain[1].list_of_votes.append(
            Vote("fake_voter", "CAND_001", test_election.id)
        )
        
        is_valid, message = blockchain.is_chain_valid()
        
        assert is_valid is False
        assert "tampered" in message.lower() or "invalid" in message.lower()
    
    def test_get_results(self, db_manager, test_election):
        """Test getting election results"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        # Add votes
        candidates_dict = {"CAND_001": "Alice", "CAND_002": "Bob", "CAND_003": "Carol"}
        
        votes = [
            Vote("voter1", "CAND_001", test_election.id),
            Vote("voter2", "CAND_001", test_election.id),
            Vote("voter3", "CAND_002", test_election.id),
        ]
        
        for vote in votes:
            blockchain.add_vote(vote, list(candidates_dict.keys()), "test@example.com")
        
        blockchain.mine_pending_votes("test@example.com")
        
        results = blockchain.get_results(candidates_dict)
        
        assert results["CAND_001"] == 2
        assert results["CAND_002"] == 1
        assert results["CAND_003"] == 0
    
    def test_voter_receipt(self, db_manager, test_election):
        """Test generating voter receipt"""
        blockchain = Blockchain(test_election.id, db_manager, difficulty=2)
        db_manager.update_election_status(test_election.id, 'active')
        
        vote = Vote("voter123", "CAND_001", test_election.id)
        blockchain.add_vote(vote, ["CAND_001", "CAND_002"], "test@example.com")
        blockchain.mine_pending_votes("test@example.com")
        
        receipt = blockchain.get_voter_receipt("voter123")
        
        assert receipt is not None
        assert receipt["voter_id"] == "voter123"
        assert receipt["candidate_id"] == "CAND_001"
        assert receipt["block_number"] == 1
        assert "verification" in receipt

# Integration Tests
class TestIntegration:
    def test_complete_voting_flow(self, db_manager):
        """Test complete voting workflow from creation to results"""
        # Create election
        start_time = datetime.datetime.now()
        end_time = start_time + datetime.timedelta(days=7)
        
        election = db_manager.create_election(
            title="Integration Test Election",
            description="Full workflow test",
            start_time=start_time,
            end_time=end_time,
            created_by="admin@example.com",
            difficulty=2
        )
        
        # Add candidates
        db_manager.add_candidate(election.id, "CAND_001", "Candidate A", "Party A")
        db_manager.add_candidate(election.id, "CAND_002", "Candidate B", "Party B")
        
        # Activate election
        db_manager.update_election_status(election.id, 'active')
        
        # Initialize blockchain
        blockchain = Blockchain(election.id, db_manager, difficulty=2)
        
        # Simulate voting
        voters = [f"voter{i}" for i in range(5)]
        candidates_dict = {"CAND_001": "Candidate A", "CAND_002": "Candidate B"}
        
        for i, voter_id in enumerate(voters):
            candidate = "CAND_001" if i % 2 == 0 else "CAND_002"
            vote = Vote(voter_id, candidate, election.id)
            success, msg = blockchain.add_vote(
                vote,
                list(candidates_dict.keys()),
                f"{voter_id}@example.com"
            )
            assert success is True
        
        # Mine blocks
        success, msg = blockchain.mine_pending_votes("admin@example.com")
        assert success is True
        
        # Verify results
        results = blockchain.get_results(candidates_dict)
        assert results["CAND_001"] == 3
        assert results["CAND_002"] == 2
        
        # Verify chain is valid
        is_valid, msg = blockchain.is_chain_valid()
        assert is_valid is True
        
        # Close election
        db_manager.update_election_status(election.id, 'closed')
        election = db_manager.get_election_by_id(election.id)
        assert election.status == 'closed'

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
