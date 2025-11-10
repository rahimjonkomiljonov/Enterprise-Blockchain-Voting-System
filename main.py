"""
Enterprise Blockchain Voting System - Main Application
A production-grade voting system with admin panel, analytics, and PDF reports
"""
import streamlit as st
import datetime
import hashlib
from google_auth_oauthlib.flow import Flow
from google.oauth2 import id_token
import google.auth.transport.requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Import custom modules
from app_classes import Vote, Block, Blockchain
from database import DatabaseManager, User, Election, Candidate
from utils import (generate_election_report_pdf, generate_voter_receipt_pdf, 
                   calculate_analytics, format_election_summary)

# Page Configuration
st.set_page_config(
    page_title="Enterprise Voting System",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stat-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 0.25rem;
        color: #155724;
    }
    .warning-box {
        padding: 1rem;
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 0.25rem;
        color: #856404;
    }
    </style>
""", unsafe_allow_html=True)

# Google OAuth Configuration
GOOGLE_CLIENT_CONFIG = {
    "web": {
        "client_id": st.secrets["GOOGLE_CLIENT_ID"],
        "client_secret": st.secrets["GOOGLE_CLIENT_SECRET"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": [st.secrets["REDIRECT_URI"]],
    }
}

# Initialize Google OAuth flow
@st.cache_resource
def create_oauth_flow():
    flow = Flow.from_client_config(
        GOOGLE_CLIENT_CONFIG,
        scopes=['openid', 'https://www.googleapis.com/auth/userinfo.email', 
                'https://www.googleapis.com/auth/userinfo.profile'],
        redirect_uri=GOOGLE_CLIENT_CONFIG['web']['redirect_uris'][0]
    )
    return flow

def generate_voter_id(email):
    """Generate a unique voter ID based on email."""
    return hashlib.sha256(email.encode()).hexdigest()[:16].upper()

# Initialize Database Manager
@st.cache_resource
def get_database_manager():
    """Get or create database manager instance"""
    return DatabaseManager('sqlite:///voting_system.db')

# Initialize session state
def init_session_state():
    """Initialize all session state variables"""
    if 'db_manager' not in st.session_state:
        st.session_state.db_manager = get_database_manager()
    
    if 'user_email' not in st.session_state:
        st.session_state.user_email = None
    
    if 'user_role' not in st.session_state:
        st.session_state.user_role = None
    
    if 'voter_id' not in st.session_state:
        st.session_state.voter_id = None
    
    if 'current_election_id' not in st.session_state:
        st.session_state.current_election_id = None
    
    if 'blockchain' not in st.session_state:
        st.session_state.blockchain = None

# Authentication Functions
def handle_google_auth():
    """Handle Google OAuth authentication"""
    try:
        code = st.query_params.get("code")
        if code and not st.session_state.user_email:
            flow = create_oauth_flow()
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            # Get user info from Google
            request = google.auth.transport.requests.Request()
            id_info = id_token.verify_oauth2_token(
                credentials.id_token, request, GOOGLE_CLIENT_CONFIG['web']['client_id']
            )
            
            if id_info.get('email'):
                email = id_info['email']
                name = id_info.get('name', email.split('@')[0])
                voter_id = generate_voter_id(email)
                
                # Get or create user in database
                user = st.session_state.db_manager.get_user_by_email(email)
                if not user:
                    user = st.session_state.db_manager.create_user(
                        email=email,
                        voter_id=voter_id,
                        full_name=name,
                        role='voter'
                    )
                    # Get user again after creation to avoid detached instance
                    user = st.session_state.db_manager.get_user_by_email(email)
                
                # Set session state - safely access attributes
                st.session_state.user_email = email
                st.session_state.voter_id = voter_id if user is None else user.voter_id
                st.session_state.user_role = 'voter' if user is None else user.role
                
                # Clear URL parameters
                st.query_params.clear()
                st.rerun()
    except Exception as e:
        st.error(f"Authentication error: {str(e)}")
        st.query_params.clear()

def render_login():
    """Render login interface"""
    st.sidebar.header("🔐 Authentication")
    flow = create_oauth_flow()
    auth_url, _ = flow.authorization_url(prompt='consent')
    st.sidebar.markdown(f"[🔑 Login with Google]({auth_url})")
    st.sidebar.info("Please log in to access the voting system")

def render_user_info():
    """Render logged-in user information"""
    st.sidebar.success(f"✓ Logged in as: {st.session_state.user_email}")
    
    # Handle None role gracefully
    user_role = st.session_state.user_role or 'voter'
    st.sidebar.info(f"Role: {user_role.upper()}")
    
    masked_id = f"{st.session_state.voter_id[:6]}...{st.session_state.voter_id[-4:]}"
    st.sidebar.caption(f"Voter ID: {masked_id}")
    
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        # Clear session state
        for key in list(st.session_state.keys()):
            if key != 'db_manager':
                del st.session_state[key]
        # Also clear any OAuth query params like ?code= to prevent invalid_grant on rerun
        st.query_params.clear()
        st.rerun()

# Admin Panel Functions
def render_admin_panel():
    """Render the admin control panel"""
    st.header("⚙️ Admin Control Panel")
    
    tab1, tab2, tab3, tab4 = st.tabs(["Elections", "Users", "Analytics", "Audit Logs"])
    
    with tab1:
        render_election_management()
    
    with tab2:
        render_user_management()
    
    with tab3:
        render_global_analytics()
    
    with tab4:
        render_audit_logs()

def render_election_management():
    """Render election management interface"""
    st.subheader("📋 Election Management")
    
    # Create new election
    with st.expander("➕ Create New Election", expanded=False):
        with st.form("create_election_form"):
            title = st.text_input("Election Title*")
            description = st.text_area("Description")
            
            col1, col2 = st.columns(2)
            with col1:
                start_date = st.date_input("Start Date", datetime.date.today())
                start_time = st.time_input("Start Time", datetime.time(9, 0))
            with col2:
                end_date = st.date_input("End Date", datetime.date.today() + datetime.timedelta(days=7))
                end_time = st.time_input("End Time", datetime.time(17, 0))
            
            difficulty = st.slider("Mining Difficulty", 1, 5, 3)
            
            # Candidate input
            st.write("**Candidates**")
            num_candidates = st.number_input("Number of Candidates", min_value=2, max_value=20, value=4)
            
            candidates_data = []
            for i in range(num_candidates):
                col_id, col_name, col_party = st.columns([1, 2, 2])
                with col_id:
                    cand_id = st.text_input(f"ID {i+1}", value=f"CAND_{i+1:03d}", key=f"cand_id_{i}")
                with col_name:
                    cand_name = st.text_input(f"Name {i+1}", key=f"cand_name_{i}")
                with col_party:
                    cand_party = st.text_input(f"Party {i+1}", key=f"cand_party_{i}")
                
                if cand_name:
                    candidates_data.append({
                        'id': cand_id,
                        'name': cand_name,
                        'party': cand_party
                    })
            
            submitted = st.form_submit_button("Create Election", type="primary")
            
            if submitted:
                if not title:
                    st.error("Please provide an election title")
                elif len(candidates_data) < 2:
                    st.error("Please provide at least 2 candidates with names")
                else:
                    try:
                        # Create election
                        start_datetime = datetime.datetime.combine(start_date, start_time)
                        end_datetime = datetime.datetime.combine(end_date, end_time)
                        
                        election = st.session_state.db_manager.create_election(
                            title=title,
                            description=description,
                            start_time=start_datetime,
                            end_time=end_datetime,
                            created_by=st.session_state.user_email,
                            difficulty=difficulty
                        )
                        
                        # Add candidates
                        for cand in candidates_data:
                            st.session_state.db_manager.add_candidate(
                                election_id=election.id,
                                candidate_id=cand['id'],
                                name=cand['name'],
                                party=cand['party']
                            )
                        
                        st.success(f"✓ Election '{title}' created successfully!")
                        st.session_state.db_manager.log_audit(
                            user_email=st.session_state.user_email,
                            action='ELECTION_CREATED',
                            resource_type='election',
                            resource_id=election.id
                        )
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error creating election: {str(e)}")
    
    # List existing elections
    st.subheader("Existing Elections")
    elections = st.session_state.db_manager.get_all_elections()
    
    if elections:
        for election in elections:
            status_display = (election.status or 'draft').upper()
            with st.expander(f"🗳️ {election.title} - {status_display}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write("**Details**")
                    st.write(f"ID: {election.id}")
                    st.write(f"Status: {election.status}")
                    st.write(f"Created: {election.created_at.strftime('%Y-%m-%d %H:%M')}")
                
                with col2:
                    st.write("**Timeline**")
                    st.write(f"Start: {election.start_time.strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"End: {election.end_time.strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"Difficulty: {election.difficulty}")
                
                with col3:
                    st.write("**Actions**")
                    
                    if election.status == 'draft':
                        if st.button("🟢 Activate", key=f"activate_{election.id}"):
                            st.session_state.db_manager.update_election_status(election.id, 'active')
                            st.success("Election activated!")
                            st.rerun()
                    
                    if election.status == 'active':
                        if st.button("🔴 Close", key=f"close_{election.id}"):
                            st.session_state.db_manager.update_election_status(election.id, 'closed')
                            st.success("Election closed!")
                            st.rerun()
                    
                    if st.button("📊 View Details", key=f"view_{election.id}"):
                        st.session_state.current_election_id = election.id
                        st.rerun()
                
                # Show candidates
                candidates = st.session_state.db_manager.get_candidates_by_election(election.id)
                if candidates:
                    st.write("**Candidates:**")
                    for cand in candidates:
                        st.write(f"- {cand.name} ({cand.candidate_id}) - {cand.party or 'Independent'}")
    else:
        st.info("No elections created yet")

def render_user_management():
    """Render user management interface"""
    st.subheader("👥 User Management")
    
    session = st.session_state.db_manager.get_session()
    try:
        users = session.query(User).all()
        
        if users:
            # Create DataFrame
            user_data = []
            for user in users:
                user_data.append({
                    'Email': user.email,
                    'Name': user.full_name or 'N/A',
                    'Role': user.role,
                    'Voter ID': user.voter_id[:12] + '...',
                    'Created': user.created_at.strftime('%Y-%m-%d'),
                    'Active': '✓' if user.is_active else '✗'
                })
            
            df = pd.DataFrame(user_data)
            st.dataframe(df, use_container_width=True)
            
            st.metric("Total Users", len(users))
        else:
            st.info("No users registered yet")
    finally:
        st.session_state.db_manager.close_session(session)

def render_global_analytics():
    """Render global system analytics"""
    st.subheader("📈 System Analytics")
    
    session = st.session_state.db_manager.get_session()
    try:
        from database import VoteDB, BlockDB
        
        # Get statistics
        total_elections = session.query(Election).count()
        total_votes = session.query(VoteDB).filter_by(is_pending=False).count()
        total_blocks = session.query(BlockDB).count()
        total_users = session.query(User).count()
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Elections", total_elections)
        col2.metric("Total Votes", total_votes)
        col3.metric("Blocks Mined", total_blocks)
        col4.metric("Registered Users", total_users)
        
        # Vote activity over time
        st.subheader("Vote Activity Over Time")
        votes = session.query(VoteDB).filter_by(is_pending=False).all()
        
        if votes:
            vote_dates = [v.timestamp.date() for v in votes]
            date_counts = pd.Series(vote_dates).value_counts().sort_index()
            
            fig = px.line(x=date_counts.index, y=date_counts.values,
                         labels={'x': 'Date', 'y': 'Number of Votes'},
                         title='Votes Cast Per Day')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No vote data available yet")
            
    finally:
        st.session_state.db_manager.close_session(session)

def render_audit_logs():
    """Render audit log viewer"""
    st.subheader("📜 Audit Logs")
    
    from database import AuditLog
    session = st.session_state.db_manager.get_session()
    try:
        logs = session.query(AuditLog).order_by(
            AuditLog.timestamp.desc()
        ).limit(100).all()
        
        if logs:
            log_data = []
            for log in logs:
                log_data.append({
                    'Timestamp': log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'User': log.user_email,
                    'Action': log.action,
                    'Resource': f"{log.resource_type or 'N/A'} #{log.resource_id or '-'}"
                })
            
            df = pd.DataFrame(log_data)
            st.dataframe(df, use_container_width=True, height=400)
        else:
            st.info("No audit logs yet")
    finally:
        st.session_state.db_manager.close_session(session)

# Voter Interface Functions
def render_voter_interface():
    """Render the voter interface"""
    st.header("🗳️ Cast Your Vote")
    
    # Block admins from voting
    user_role = st.session_state.user_role or 'voter'
    if user_role == 'admin':
        st.warning("Admins cannot vote. Switch to a voter account to cast a vote.")
        return
    
    # Get active elections
    elections = st.session_state.db_manager.get_active_elections()
    
    if not elections:
        st.warning("No active elections at this time. Please check back later.")
        return
    
    # Election selector
    election_options = {e.id: f"{e.title} (Ends: {e.end_time.strftime('%Y-%m-%d %H:%M')})" 
                       for e in elections}
    
    selected_election_id = st.selectbox(
        "Select Election",
        options=list(election_options.keys()),
        format_func=lambda x: election_options[x]
    )
    
    if selected_election_id:
        render_voting_form(selected_election_id)

def render_voting_form(election_id):
    """Render voting form for a specific election"""
    # Extra safety: prevent admin from accessing the form
    if (st.session_state.user_role or 'voter') == 'admin':
        st.error("Admins are not permitted to vote.")
        return
    election = st.session_state.db_manager.get_election_by_id(election_id)
    candidates = st.session_state.db_manager.get_candidates_by_election(election_id)
    
    if not candidates:
        st.error("No candidates available for this election")
        return
    
    # Initialize blockchain for this election
    if (st.session_state.current_election_id != election_id or 
        st.session_state.blockchain is None):
        st.session_state.blockchain = Blockchain(
            election_id=election_id,
            db_manager=st.session_state.db_manager,
            difficulty=election.difficulty
        )
        st.session_state.current_election_id = election_id
    
    blockchain = st.session_state.blockchain
    
    # Check if user has already voted
    if st.session_state.voter_id in blockchain.registered_voters:
        st.success("✓ You have already voted in this election")
        
        # Show receipt
        receipt = blockchain.get_voter_receipt(st.session_state.voter_id)
        if receipt:
            st.subheader("Your Voting Receipt")
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.write(f"**Block Number:** {receipt['block_number']}")
                st.write(f"**Timestamp:** {receipt['timestamp']}")
                st.write(f"**Status:** {receipt['verification']}")
            
            with col2:
                # Find candidate name
                cand_name = next((c.name for c in candidates 
                                if c.candidate_id == receipt['candidate_id']), 'Unknown')
                
                pdf_bytes = generate_voter_receipt_pdf(
                    receipt, election.title, cand_name
                )
                st.download_button(
                    "📄 Download Receipt",
                    data=pdf_bytes,
                    file_name=f"voting_receipt_{st.session_state.voter_id}.pdf",
                    mime="application/pdf"
                )
        return
    
    # Voting form
    st.subheader(f"Election: {election.title}")
    if election.description:
        st.write(election.description)
    
    # Display candidates
    candidate_options = {c.candidate_id: f"{c.name} - {c.party or 'Independent'}" 
                        for c in candidates}
    
    selected_candidate = st.radio(
        "Select your candidate:",
        options=list(candidate_options.keys()),
        format_func=lambda x: candidate_options[x]
    )
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if st.button("✓ Submit Vote", type="primary", use_container_width=True):
            try:
                vote = Vote(
                    voter_id=st.session_state.voter_id,
                    candidate_id=selected_candidate,
                    election_id=election_id
                )
                
                valid_ids = [c.candidate_id for c in candidates]
                success, message = blockchain.add_vote(
                    vote, valid_ids, st.session_state.user_email
                )
                
                if success:
                    st.success(message)
                    st.balloons()
                    st.rerun()
                else:
                    st.error(message)
            except Exception as e:
                st.error(f"Error submitting vote: {str(e)}")
    
    with col2:
        # Show pending votes count
        st.metric("Pending Votes", len(blockchain.pending_votes))

# Election Dashboard
def render_election_dashboard(election_id):
    """Render comprehensive dashboard for an election"""
    election = st.session_state.db_manager.get_election_by_id(election_id)
    candidates = st.session_state.db_manager.get_candidates_by_election(election_id)
    
    if not election:
        st.error("Election not found")
        return
    
    # Initialize blockchain
    blockchain = Blockchain(
        election_id=election_id,
        db_manager=st.session_state.db_manager,
        difficulty=election.difficulty
    )
    
    st.title(f"📊 {election.title}")
    
    # Back button for admin
    user_role = st.session_state.user_role or 'voter'
    if user_role == 'admin':
        if st.button("← Back to Admin Panel"):
            st.session_state.current_election_id = None
            st.rerun()
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Results", "⛏️ Mining", "🔗 Blockchain", "📄 Reports"])
    
    with tab1:
        render_election_results(blockchain, candidates, election)
    
    with tab2:
        render_mining_interface(blockchain, election)
    
    with tab3:
        render_blockchain_explorer(blockchain)
    
    with tab4:
        render_report_generator(blockchain, candidates, election)

def render_election_results(blockchain, candidates, election):
    """Render election results with visualizations"""
    st.subheader("Live Election Results")
    
    candidates_dict = {c.candidate_id: c.name for c in candidates}
    results = blockchain.get_results(candidates_dict)
    
    # Check for errors
    is_error = any(isinstance(val, str) and "Error" in val for val in results.values())
    
    if is_error:
        st.error("⚠️ Cannot display results - blockchain integrity compromised")
        return
    
    total_votes = sum(results.values())
    
    if total_votes == 0:
        st.info("No votes have been counted yet")
        return
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Votes", total_votes)
    col2.metric("Blocks", len(blockchain.chain))
    col3.metric("Pending", len(blockchain.pending_votes))
    
    # Results chart
    results_data = []
    for cand_id, votes in results.items():
        cand_name = candidates_dict[cand_id]
        percentage = (votes / total_votes * 100) if total_votes > 0 else 0
        results_data.append({
            'Candidate': cand_name,
            'Votes': votes,
            'Percentage': percentage
        })
    
    df = pd.DataFrame(results_data).sort_values('Votes', ascending=False)
    
    # Bar chart
    fig = px.bar(df, x='Candidate', y='Votes', 
                 text='Votes',
                 title='Vote Distribution',
                 color='Votes',
                 color_continuous_scale='Blues')
    fig.update_traces(textposition='outside')
    st.plotly_chart(fig, use_container_width=True)
    
    # Pie chart
    fig2 = px.pie(df, values='Votes', names='Candidate',
                  title='Vote Share')
    st.plotly_chart(fig2, use_container_width=True)
    
    # Results table
    st.subheader("Detailed Results")
    df['Rank'] = range(1, len(df) + 1)
    df['Percentage'] = df['Percentage'].apply(lambda x: f"{x:.2f}%")
    st.dataframe(df[['Rank', 'Candidate', 'Votes', 'Percentage']], 
                 use_container_width=True, hide_index=True)

def render_mining_interface(blockchain, election):
    """Render mining interface"""
    st.subheader("⛏️ Mine Pending Votes")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if blockchain.pending_votes:
            st.write(f"**{len(blockchain.pending_votes)} votes waiting to be mined**")
            
            with st.container(height=200):
                for i, vote in enumerate(blockchain.pending_votes):
                    st.text(f"{i+1}. Vote cast at {vote.timestamp.strftime('%H:%M:%S')}")
        else:
            st.info("No pending votes")
    
    with col2:
        st.metric("Difficulty", blockchain.difficulty)
        st.caption("Leading zeros required in hash")
    
    if blockchain.pending_votes:
        if st.button("⛏️ Start Mining", type="primary", use_container_width=True):
            with st.spinner(f"Mining block... (difficulty: {blockchain.difficulty})"):
                import time
                start_time = time.time()
                
                success, message = blockchain.mine_pending_votes(
                    st.session_state.user_email
                )
                
                elapsed = time.time() - start_time
                
                if success:
                    st.success(f"{message}\nMining time: {elapsed:.2f}s")
                    st.balloons()
                    st.rerun()
                else:
                    st.error(message)

def render_blockchain_explorer(blockchain):
    """Render blockchain explorer"""
    st.subheader("🔗 Blockchain Explorer")
    
    is_valid, message = blockchain.is_chain_valid()
    
    if is_valid:
        st.success(f"✓ {message}")
    else:
        st.error(f"✗ {message}")
    
    # Chain stats
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Blocks", len(blockchain.chain))
    col2.metric("Difficulty", blockchain.difficulty)
    
    if blockchain.chain:
        latest_hash = blockchain.chain[-1].block_hash
        col3.metric("Latest Hash", f"{latest_hash[:8]}...")
    
    # Block explorer
    st.subheader("Blocks")
    
    for block in reversed(blockchain.chain):
        is_genesis = block.block_number == 0
        
        with st.expander(
            f"Block #{block.block_number} - {len(block.list_of_votes)} votes" + 
            (" (Genesis)" if is_genesis else "")
        ):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Timestamp:** {block.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                st.write(f"**Votes:** {len(block.list_of_votes)}")
                st.write(f"**Proof:** {block.proof}")
            
            with col2:
                st.write(f"**Hash:**")
                st.code(block.block_hash, language=None)
                st.write(f"**Previous Hash:**")
                st.code(block.previous_hash, language=None)
            
            if block.list_of_votes:
                st.write("**Votes in this block:**")
                for vote in block.list_of_votes:
                    st.text(f"• Voter {vote.voter_id[:8]}... → {vote.candidate_id}")

def render_report_generator(blockchain, candidates, election):
    """Render report generation interface"""
    st.subheader("📄 Generate Reports")
    
    candidates_dict = {c.candidate_id: c.name for c in candidates}
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Election Report**")
        st.write("Comprehensive PDF report with results and blockchain verification")
        
        if st.button("Generate Election Report", use_container_width=True):
            try:
                # Prepare data
                results = blockchain.get_results(candidates_dict)
                is_valid, message = blockchain.is_chain_valid()
                
                election_data = {
                    'title': election.title,
                    'description': election.description or '',
                    'start_time': election.start_time.strftime('%Y-%m-%d %H:%M'),
                    'end_time': election.end_time.strftime('%Y-%m-%d %H:%M'),
                    'status': election.status
                }
                
                blockchain_data = {
                    'is_valid': is_valid,
                    'message': message,
                    'total_blocks': len(blockchain.chain),
                    'total_votes': sum(results.values()),
                    'latest_hash': blockchain.chain[-1].block_hash if blockchain.chain else 'N/A',
                    'difficulty': blockchain.difficulty
                }
                
                # Format results with candidate names
                formatted_results = {
                    candidates_dict[cid]: count 
                    for cid, count in results.items()
                }
                
                # Generate PDF
                pdf_bytes = generate_election_report_pdf(
                    election_data, formatted_results, blockchain_data
                )
                
                st.download_button(
                    "📥 Download Report",
                    data=pdf_bytes,
                    file_name=f"election_report_{election.id}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                
            except Exception as e:
                st.error(f"Error generating report: {str(e)}")
    
    with col2:
        st.write("**Text Summary**")
        st.write("Quick summary of election status")
        
        if st.button("Generate Summary", use_container_width=True):
            summary = format_election_summary(election, blockchain, candidates_dict)
            st.text_area("Summary", summary, height=300)

# Main Application
def main():
    """Main application entry point"""
    
    # Initialize session state
    init_session_state()
    
    # Handle authentication
    handle_google_auth()
    
    # Render header
    st.markdown('<div class="main-header">🗳️ Enterprise Blockchain Voting System</div>', 
                unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Secure, Transparent, Immutable Elections</div>', 
                unsafe_allow_html=True)
    
    # Sidebar
    if not st.session_state.user_email:
        render_login()
        
        # Landing page
        st.info("👈 Please log in with Google to access the voting system")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("🔒 Secure")
            st.write("Blockchain-verified votes that cannot be altered")
        with col2:
            st.subheader("🌐 Transparent")
            st.write("All votes are publicly auditable")
        with col3:
            st.subheader("⚡ Efficient")
            st.write("Real-time results with proof-of-work mining")
        
        return
    
    # Logged in interface
    render_user_info()
    
    # Navigation
    st.sidebar.markdown("---")
    st.sidebar.header("📍 Navigation")
    
    # Role-based navigation
    user_role = st.session_state.user_role or 'voter'
    if user_role == 'admin':
        page = st.sidebar.radio(
            "Go to",
            ["Admin Panel", "View Election"]
        )
        
        if page == "Admin Panel":
            render_admin_panel()
        elif page == "View Election":
            if st.session_state.current_election_id:
                render_election_dashboard(st.session_state.current_election_id)
            else:
                st.info("No election selected. Please select an election from the Admin Panel.")
    else:
        # Regular voter
        page = st.sidebar.radio(
            "Go to",
            ["Vote", "My Receipt"]
        )
        
        if page == "Vote":
            render_voter_interface()
        elif page == "My Receipt":
            st.header("📜 My Voting Receipts")
            
            # Show receipts for all elections user has voted in
            elections = st.session_state.db_manager.get_all_elections()
            
            for election in elections:
                blockchain = Blockchain(
                    election_id=election.id,
                    db_manager=st.session_state.db_manager,
                    difficulty=election.difficulty
                )
                
                receipt = blockchain.get_voter_receipt(st.session_state.voter_id)
                
                if receipt:
                    with st.expander(f"🗳️ {election.title}"):
                        st.write(f"**Status:** {receipt['verification']}")
                        st.write(f"**Block:** #{receipt['block_number']}")
                        st.write(f"**Time:** {receipt['timestamp']}")
                        
                        candidates = st.session_state.db_manager.get_candidates_by_election(election.id)
                        cand_name = next((c.name for c in candidates 
                                        if c.candidate_id == receipt['candidate_id']), 'Unknown')
                        
                        pdf_bytes = generate_voter_receipt_pdf(
                            receipt, election.title, cand_name
                        )
                        st.download_button(
                            "📄 Download Receipt",
                            data=pdf_bytes,
                            file_name=f"receipt_{election.id}.pdf",
                            mime="application/pdf"
                        )

if __name__ == "__main__":
    main()