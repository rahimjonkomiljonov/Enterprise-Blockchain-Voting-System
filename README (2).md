# Enterprise Blockchain Voting System

A production-grade, blockchain-verified voting platform built with Python, Streamlit, and SQLAlchemy. This system demonstrates enterprise-level features including admin panels, persistent storage, real-time analytics, PDF report generation, and cryptographic vote verification.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🌟 Key Features

### Core Voting Features
- **🔒 Blockchain-Verified Votes**: All votes are cryptographically secured and immutable
- **🔐 Google OAuth Authentication**: Secure single sign-on with Google accounts
- **🗳️ One Vote Per User**: Cryptographic voter ID ensures each user can only vote once
- **⛏️ Proof-of-Work Mining**: Configurable difficulty for block mining
- **📊 Real-Time Results**: Live vote counting with interactive visualizations
- **📜 Voter Receipts**: Cryptographic proof that votes were counted

### Enterprise Features
- **👑 Admin Panel**: Complete election management dashboard
- **📅 Multiple Elections**: Support for concurrent elections
- **💾 Persistent Storage**: SQLAlchemy-based database (SQLite/PostgreSQL)
- **📈 Analytics Dashboard**: Comprehensive voting statistics and trends
- **📄 PDF Reports**: Professional election reports with blockchain verification
- **🔍 Audit Logs**: Complete activity tracking for compliance
- **🎨 Modern UI**: Clean, responsive interface with Plotly visualizations

### Technical Highlights
- **Object-Oriented Architecture**: Clean separation of concerns
- **Database Persistence**: All data survives app restarts
- **Blockchain Validation**: Continuous chain integrity verification
- **Test Coverage**: Comprehensive pytest test suite
- **Type Safety**: Type hints throughout codebase
- **Production-Ready**: Error handling, logging, and security best practices

## 📋 Table of Contents

- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Architecture](#-architecture)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [API Documentation](#-api-documentation)
- [Contributing](#-contributing)
- [License](#-license)

## 🚀 Installation

### Prerequisites

- Python 3.9 or higher
- pip package manager
- Google Cloud Console account (for OAuth)

### Step 1: Clone the Repository

```bash
git clone https://github.com/rahimjonkomiljonov/Enterprise-Blockchain-Voting-System.git
cd enterprise-voting-system
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Set Up Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google+ API
4. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Configure OAuth consent screen
6. Create OAuth 2.0 credentials:
   - Application type: **Web application**
   - Authorized JavaScript origins: `http://localhost:8501`
   - Authorized redirect URIs: `http://localhost:8501`
7. Copy your **Client ID** and **Client Secret**

### Step 5: Configure Secrets

```bash
# Copy the example secrets file
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# Edit the file and add your credentials
nano .streamlit/secrets.toml
```

Update with your actual credentials:
```toml
GOOGLE_CLIENT_ID = "your-actual-client-id.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET = "your-actual-client-secret"
REDIRECT_URI = "http://localhost:8501"
```

⚠️ **Important**: Never commit `secrets.toml` to version control!

## ⚙️ Configuration

### Database Configuration

By default, the system uses SQLite (`voting_system.db`). For production, switch to PostgreSQL:

In `database.py`, change the connection string:
```python
# SQLite (default)
DatabaseManager('sqlite:///voting_system.db')

# PostgreSQL (production)
DatabaseManager('postgresql://user:password@localhost/voting_db')
```

### Mining Difficulty

Adjust proof-of-work difficulty when creating elections (1-5):
- **1-2**: Fast mining (~1 second) - good for demos
- **3**: Moderate (~5-10 seconds) - default
- **4-5**: Slow (~30+ seconds) - production security

## 📖 Usage

### Starting the Application

```bash
streamlit run main.py
```

The application will open in your browser at `http://localhost:8501`

### For Regular Users (Voters)

1. **Login**: Click "Login with Google" in the sidebar
2. **Select Election**: Choose an active election
3. **Cast Vote**: Select a candidate and submit
4. **Get Receipt**: Download your cryptographic voting receipt
5. **View Receipt**: Access your receipts anytime in "My Receipt" section

### For Administrators

1. **Login**: Login with an admin account
2. **Create Election**:
   - Go to Admin Panel → Elections → Create New Election
   - Set title, description, and dates
   - Add candidates
   - Set mining difficulty
3. **Activate Election**: Change status from "draft" to "active"
4. **Monitor**: View real-time analytics and voting activity
5. **Generate Reports**: Download PDF reports with blockchain verification
6. **Close Election**: End voting when election period expires

### Creating Your First Admin User

After first launch, you need to promote a user to admin:

```python
# Run this in Python console or create a script
from database import DatabaseManager

db = DatabaseManager('sqlite:///voting_system.db')
session = db.get_session()

# Get your user
from database import User
user = session.query(User).filter_by(email='your-email@gmail.com').first()

# Promote to admin
user.role = 'admin'
session.commit()
session.close()
```

## 🏗️ Architecture

### Project Structure

```
enterprise-voting-system/
├── main.py                 # Streamlit application entry point
├── app_classes.py          # Core blockchain classes (Vote, Block, Blockchain)
├── database.py             # Database models and manager
├── utils.py                # PDF generation and analytics utilities
├── test_voting_system.py  # Comprehensive test suite
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── .streamlit/
│   ├── config.toml        # Streamlit configuration
│   └── secrets.toml       # OAuth credentials (not in repo)
└── voting_system.db       # SQLite database (created on first run)
```

### Data Flow

```
User Login (Google OAuth)
    ↓
User/Admin Interface
    ↓
Database Layer (SQLAlchemy)
    ↓
Blockchain Logic (Vote → Block → Chain)
    ↓
Persistent Storage (SQLite/PostgreSQL)
    ↓
Verification & Results
    ↓
PDF Reports & Receipts
```

### Key Classes

#### `Vote`
Represents a single vote with voter ID, candidate ID, and timestamp.

#### `Block`
Contains a list of votes, timestamp, proof-of-work, and hash linking to previous block.

#### `Blockchain`
Manages the chain, pending votes, mining, and validation. Integrates with database for persistence.

#### `DatabaseManager`
Handles all database operations including users, elections, candidates, blocks, and votes.

### Database Schema

```sql
Users
- id (PK)
- email (unique)
- voter_id (unique, indexed)
- full_name
- role (admin/voter)
- created_at

Elections
- id (PK)
- title
- description
- start_time
- end_time
- status (draft/active/closed)
- difficulty
- created_by

Candidates
- id (PK)
- candidate_id
- name
- party
- election_id (FK)

Votes
- id (PK)
- voter_id (FK)
- candidate_id
- election_id (FK)
- timestamp
- block_id (FK)
- is_pending

Blocks
- id (PK)
- block_number
- election_id (FK)
- timestamp
- previous_hash
- block_hash
- proof
- vote_count

AuditLogs
- id (PK)
- user_email
- action
- resource_type
- resource_id
- details (JSON)
- timestamp
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Install pytest
pip install pytest pytest-cov

# Run all tests
pytest test_voting_system.py -v

# Run with coverage report
pytest test_voting_system.py --cov=. --cov-report=html

# Run specific test class
pytest test_voting_system.py::TestBlockchain -v
```

### Test Coverage

The test suite includes:
- ✅ Vote creation and validation
- ✅ Block hashing and integrity
- ✅ Blockchain mining and validation
- ✅ Database operations (CRUD)
- ✅ Vote counting and results
- ✅ Duplicate vote prevention
- ✅ Chain tampering detection
- ✅ Complete integration workflows

## 🌐 Deployment

### Docker Deployment (Recommended)

Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "main.py"]
```

Build and run:

```bash
docker build -t voting-system .
docker run -p 8501:8501 -v $(pwd)/.streamlit:/app/.streamlit voting-system
```

### Cloud Deployment (Streamlit Cloud)

1. Push code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repository
4. Add secrets in Streamlit Cloud settings
5. Deploy!

### Production Considerations

1. **Database**: Use PostgreSQL instead of SQLite
2. **Secrets Management**: Use environment variables or cloud secret managers
3. **HTTPS**: Always use HTTPS in production
4. **Backup**: Regular database backups
5. **Monitoring**: Add logging and error tracking (e.g., Sentry)
6. **Rate Limiting**: Implement rate limiting for API endpoints
7. **Scaling**: Consider load balancing for high traffic

## 📚 API Documentation

### DatabaseManager Methods

```python
# User Management
create_user(email, voter_id, full_name, role)
get_user_by_email(email)
get_user_by_voter_id(voter_id)

# Election Management
create_election(title, description, start_time, end_time, created_by, difficulty)
get_all_elections()
get_active_elections()
get_election_by_id(election_id)
update_election_status(election_id, status)

# Candidate Management
add_candidate(election_id, candidate_id, name, party, description)
get_candidates_by_election(election_id)

# Audit Logging
log_audit(user_email, action, resource_type, resource_id, details)
```

### Blockchain Methods

```python
# Voting
add_vote(vote, valid_candidate_ids, user_email)
mine_pending_votes(user_email)

# Validation
is_chain_valid()

# Results
get_results(candidates_dict)
get_voter_receipt(voter_id)
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guide
- Add type hints to new functions
- Write tests for new features
- Update documentation

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👤 Author

**Rahimjon Komiljonov**
- GitHub: [@rahimjonkomiljonov](https://github.com/rahimjonkomiljonov)
- LinkedIn: [Rahimjon Komiljonov](https://linkedin.com/in/rahimjon-komiljonov)
- Email: rahimjon4753@gmail.com

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Blockchain concepts inspired by Bitcoin and Ethereum
- PDF generation with [ReportLab](https://www.reportlab.com/)
- Visualizations powered by [Plotly](https://plotly.com/)

## 📞 Support

For support, please:
1. Check the [Issues](https://github.com/rahimjonkomiljonov/enterprise-voting-system/issues) page
2. Create a new issue with detailed description
3. Contact via email for urgent matters

## 🔮 Future Enhancements

- [ ] Email notifications for election events
- [ ] Multi-language support
- [ ] Mobile app (React Native)
- [ ] Advanced analytics with ML predictions
- [ ] Integration with external identity providers (SAML, LDAP)
- [ ] API endpoints for external integrations
- [ ] Distributed node simulation
- [ ] Zero-knowledge proofs for enhanced privacy

---

**⭐ If you find this project helpful, please give it a star!**
