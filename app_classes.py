"""
Enhanced blockchain classes with database persistence
"""
import datetime
import hashlib
import json
from typing import List, Tuple, Dict, Optional
from database import DatabaseManager, VoteDB, BlockDB, User, Election, Candidate

# --- Core Classes ---

class Vote:
    """Vote object for in-memory operations"""
    def __init__(self, voter_id: str, candidate_id: str, election_id: int, timestamp=None):
        """Initialize a new vote."""
        if not isinstance(voter_id, str):
            raise ValueError(f"voter_id must be a string, got {type(voter_id)}")
        if not isinstance(candidate_id, str):
            raise ValueError(f"candidate_id must be a string, got {type(candidate_id)}")
        if not voter_id.strip():
            raise ValueError("voter_id cannot be empty")
        if not candidate_id.strip():
            raise ValueError("candidate_id cannot be empty")
            
        self.voter_id = voter_id.strip()
        self.candidate_id = candidate_id.strip()
        self.election_id = election_id
        self.timestamp = timestamp if timestamp else datetime.datetime.now()

    def to_dict(self):
        """Convert vote to dictionary format."""
        return {
            "voter_id": self.voter_id,
            "candidate_id": self.candidate_id,
            "election_id": self.election_id,
            "timestamp": str(self.timestamp)
        }
    
    @classmethod
    def from_db(cls, vote_db: VoteDB):
        """Create Vote object from database model"""
        return cls(
            voter_id=vote_db.voter_id,
            candidate_id=vote_db.candidate_id,
            election_id=vote_db.election_id,
            timestamp=vote_db.timestamp
        )

    def __repr__(self):
        """String representation of the vote."""
        return f"Vote(Voter: {self.voter_id[:8]}..., Candidate: {self.candidate_id}, Election: {self.election_id}, Time: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')})"


class Block:
    """Block object for blockchain operations"""
    def __init__(self, list_of_votes: List[Vote], previous_hash: str = "0", 
                 proof: int = 0, timestamp=None, block_number: int = 0):
        self.block_number = block_number
        self.timestamp = timestamp if timestamp is not None else datetime.datetime.now()
        self.list_of_votes = list_of_votes
        self.previous_hash = previous_hash
        self.proof = proof
        self.block_hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        """Calculate the hash of the block"""
        block_content = {
            "block_number": self.block_number,
            "timestamp": str(self.timestamp),
            "list_of_votes": sorted([vote.to_dict() for vote in self.list_of_votes], 
                                   key=lambda x: x['voter_id']),
            "previous_hash": self.previous_hash,
            "proof": self.proof
        }
        block_string = json.dumps(block_content, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def to_dict(self):
        """Convert block to dictionary"""
        return {
            "block_number": self.block_number,
            "timestamp": str(self.timestamp),
            "list_of_votes": [vote.to_dict() for vote in self.list_of_votes],
            "previous_hash": self.previous_hash,
            "proof": self.proof,
            "block_hash": self.block_hash
        }
    
    @classmethod
    def from_db(cls, block_db: BlockDB, votes: List[Vote]):
        """Create Block object from database model"""
        block = cls(
            list_of_votes=votes,
            previous_hash=block_db.previous_hash,
            proof=block_db.proof,
            timestamp=block_db.timestamp,
            block_number=block_db.block_number
        )
        # Override calculated hash with stored hash
        block.block_hash = block_db.block_hash
        return block

    def __repr__(self):
        return f"Block #{self.block_number}(Time: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}, Votes: {len(self.list_of_votes)}, Hash: {self.block_hash[:10]}...)"


class Blockchain:
    """Enhanced Blockchain with database persistence"""
    
    def __init__(self, election_id: int, db_manager: DatabaseManager, difficulty: int = 3):
        """Initialize blockchain for a specific election"""
        self.election_id = election_id
        self.db_manager = db_manager
        self.difficulty = difficulty
        self.chain: List[Block] = []
        self.pending_votes: List[Vote] = []
        self.registered_voters: set = set()
        
        # Load existing blockchain from database
        self._load_from_database()
        
        # Create genesis block if chain is empty
        if not self.chain:
            self.create_genesis_block()

    def _load_from_database(self):
        """Load blockchain and pending votes from database"""
        session = self.db_manager.get_session()
        try:
            # Load all blocks for this election
            blocks_db = session.query(BlockDB).filter_by(
                election_id=self.election_id
            ).order_by(BlockDB.block_number).all()
            
            for block_db in blocks_db:
                # Load votes for this block
                votes_db = session.query(VoteDB).filter_by(
                    block_id=block_db.id,
                    election_id=self.election_id
                ).all()
                
                votes = [Vote.from_db(v) for v in votes_db]
                block = Block.from_db(block_db, votes)
                self.chain.append(block)
                
                # Add voters to registered set
                for vote in votes:
                    self.registered_voters.add(vote.voter_id)
            
            # Load pending votes
            pending_votes_db = session.query(VoteDB).filter_by(
                election_id=self.election_id,
                is_pending=True
            ).all()
            
            for vote_db in pending_votes_db:
                vote = Vote.from_db(vote_db)
                self.pending_votes.append(vote)
                self.registered_voters.add(vote.voter_id)
                
        finally:
            self.db_manager.close_session(session)

    def create_genesis_block(self):
        """Create and persist genesis block"""
        genesis_block = Block(
            list_of_votes=[], 
            previous_hash="0", 
            proof=0,
            block_number=0
        )
        self.chain.append(genesis_block)
        
        # Persist to database
        session = self.db_manager.get_session()
        try:
            block_db = BlockDB(
                block_number=0,
                election_id=self.election_id,
                timestamp=genesis_block.timestamp,
                previous_hash="0",
                block_hash=genesis_block.block_hash,
                proof=0,
                vote_count=0
            )
            session.add(block_db)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            self.db_manager.close_session(session)

    def get_last_block(self) -> Optional[Block]:
        """Get the last block in the chain"""
        return self.chain[-1] if self.chain else None

    def add_vote(self, vote: Vote, valid_candidate_ids: List[str], 
                 user_email: str = None) -> Tuple[bool, str]:
        """
        Add a new vote to pending votes with database persistence.
        Returns (success: bool, message: str)
        """
        if not isinstance(vote, Vote):
            return False, "Invalid vote object. Must be an instance of Vote class."
        
        if vote.voter_id in self.registered_voters:
            return False, "You have already voted in this election. Each user can only vote once."
        
        if vote.candidate_id not in valid_candidate_ids:
            return False, f"Invalid candidate ID: {vote.candidate_id}"
        
        # Check if election is active
        election = self.db_manager.get_election_by_id(self.election_id)
        if not election or not election.can_vote():
            return False, "Voting is not currently allowed for this election."
        
        # Persist vote to database
        session = self.db_manager.get_session()
        try:
            vote_db = VoteDB(
                voter_id=vote.voter_id,
                candidate_id=vote.candidate_id,
                election_id=self.election_id,
                timestamp=vote.timestamp,
                is_pending=True
            )
            session.add(vote_db)
            session.commit()
            
            # Add to in-memory structures
            self.pending_votes.append(vote)
            self.registered_voters.add(vote.voter_id)
            
            # Audit log
            if user_email:
                self.db_manager.log_audit(
                    user_email=user_email,
                    action='VOTE_CAST',
                    resource_type='vote',
                    details={
                        'election_id': self.election_id,
                        'candidate_id': vote.candidate_id
                    }
                )
            
            return True, "Vote successfully submitted and added to pending pool."
        except Exception as e:
            session.rollback()
            return False, f"Error persisting vote: {str(e)}"
        finally:
            self.db_manager.close_session(session)

    def proof_of_work(self, last_proof: int, list_of_pending_votes: List[Vote], 
                     previous_hash: str, block_timestamp: datetime.datetime,
                     block_number: int) -> int:
        """Find a valid proof of work"""
        proof = 0
        while True:
            block_content_for_pow = {
                "block_number": block_number,
                "timestamp": str(block_timestamp),
                "list_of_votes": sorted([v.to_dict() for v in list_of_pending_votes], 
                                      key=lambda x: x['voter_id']),
                "previous_hash": previous_hash,
                "proof": proof
            }
            block_string_for_pow = json.dumps(block_content_for_pow, sort_keys=True).encode()
            current_hash = hashlib.sha256(block_string_for_pow).hexdigest()
            
            if current_hash[:self.difficulty] == "0" * self.difficulty:
                return proof
            proof += 1

    def mine_pending_votes(self, user_email: str = None) -> Tuple[bool, str]:
        """
        Mine pending votes into a new block with database persistence.
        Returns (success: bool, message: str)
        """
        if not self.pending_votes:
            return False, "No pending votes to mine."

        last_block = self.get_last_block()
        if not last_block:
            return False, "Blockchain not initialized properly. Cannot mine."

        last_proof = last_block.proof
        previous_hash_for_new_block = last_block.block_hash
        block_number = len(self.chain)
        
        current_pending_votes_copy = list(self.pending_votes)
        current_block_timestamp = datetime.datetime.now()
        
        # Find proof of work
        proof = self.proof_of_work(
            last_proof, 
            current_pending_votes_copy, 
            previous_hash_for_new_block, 
            current_block_timestamp,
            block_number
        )

        # Create new block
        new_block = Block(
            list_of_votes=current_pending_votes_copy,
            previous_hash=previous_hash_for_new_block,
            proof=proof,
            timestamp=current_block_timestamp,
            block_number=block_number
        )

        # Persist to database
        session = self.db_manager.get_session()
        try:
            # Create block record
            block_db = BlockDB(
                block_number=new_block.block_number,
                election_id=self.election_id,
                timestamp=new_block.timestamp,
                previous_hash=new_block.previous_hash,
                block_hash=new_block.block_hash,
                proof=new_block.proof,
                vote_count=len(current_pending_votes_copy)
            )
            session.add(block_db)
            session.flush()  # Get block_db.id
            
            # Update votes to reference this block
            for vote in current_pending_votes_copy:
                vote_db = session.query(VoteDB).filter_by(
                    voter_id=vote.voter_id,
                    election_id=self.election_id,
                    is_pending=True
                ).first()
                
                if vote_db:
                    vote_db.block_id = block_db.id
                    vote_db.is_pending = False
            
            session.commit()
            
            # Update in-memory chain
            self.chain.append(new_block)
            self.pending_votes = [v for v in self.pending_votes if v not in current_pending_votes_copy]
            
            # Audit log
            if user_email:
                self.db_manager.log_audit(
                    user_email=user_email,
                    action='BLOCK_MINED',
                    resource_type='block',
                    resource_id=block_db.id,
                    details={
                        'election_id': self.election_id,
                        'block_number': block_number,
                        'vote_count': len(current_pending_votes_copy),
                        'proof': proof
                    }
                )
            
            return True, f"Block #{block_number} mined successfully with {len(current_pending_votes_copy)} vote(s) (Proof: {proof})"
            
        except Exception as e:
            session.rollback()
            return False, f"Error persisting block: {str(e)}"
        finally:
            self.db_manager.close_session(session)

    def is_chain_valid(self) -> Tuple[bool, str]:
        """
        Validate the blockchain integrity.
        Returns (is_valid: bool, message: str)
        """
        if not self.chain:
            return True, "Chain is empty, considered valid by default."

        if len(self.chain) == 1:
            genesis_block = self.chain[0]
            if genesis_block.previous_hash != "0" or genesis_block.proof != 0:
                return False, "Genesis block data tampered (proof or previous_hash)."
            if genesis_block.block_hash != genesis_block.calculate_hash():
                return False, "Genesis block hash is incorrect."
            return True, "Genesis block is valid."

        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]

            # Check hash integrity
            if current_block.block_hash != current_block.calculate_hash():
                return False, f"Block {i} content has been tampered (Hash mismatch)."
            
            # Check chain linkage
            if current_block.previous_hash != previous_block.block_hash:
                return False, f"Block {i}'s previous_hash does not match Block {i-1}'s hash."
            
            # Verify proof of work
            block_content_for_pow_check = {
                "block_number": current_block.block_number,
                "timestamp": str(current_block.timestamp),
                "list_of_votes": sorted([v.to_dict() for v in current_block.list_of_votes], 
                                       key=lambda x: x['voter_id']),
                "previous_hash": current_block.previous_hash,
                "proof": current_block.proof
            }
            block_string_for_pow_check = json.dumps(block_content_for_pow_check, sort_keys=True).encode()
            hash_check = hashlib.sha256(block_string_for_pow_check).hexdigest()

            if hash_check[:self.difficulty] != "0" * self.difficulty:
                return False, f"Block {i}'s Proof-of-Work is invalid."
        
        return True, "Blockchain is valid and secure."

    def get_results(self, candidates_dict: Dict[str, str]) -> Dict[str, int]:
        """
        Calculate election results from the blockchain.
        Returns a dictionary of {candidate_id: vote_count}
        """
        results = {candidate_id: 0 for candidate_id in candidates_dict.keys()}
        
        # Validate chain first
        is_valid, message = self.is_chain_valid()
        if not is_valid:
            return {candidate_id: "Error - Chain Invalid" for candidate_id in candidates_dict.keys()}

        # Count votes from all blocks (except genesis)
        for block in self.chain:
            if block.previous_hash == "0" and not block.list_of_votes:
                continue  # Skip genesis block
            
            for vote in block.list_of_votes:
                if vote.candidate_id in results:
                    results[vote.candidate_id] += 1
        
        return results
    
    def get_voter_receipt(self, voter_id: str) -> Optional[Dict]:
        """Get a receipt showing that a specific voter's vote was counted"""
        for block in self.chain:
            for vote in block.list_of_votes:
                if vote.voter_id == voter_id:
                    return {
                        'voter_id': voter_id,
                        'candidate_id': vote.candidate_id,
                        'block_number': block.block_number,
                        'block_hash': block.block_hash,
                        'timestamp': str(vote.timestamp),
                        'verification': 'Vote verified and counted in blockchain'
                    }
        return None
