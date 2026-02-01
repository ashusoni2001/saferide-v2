# Contributing to SafeRide v2

## Prerequisites

Before starting any work on this project, ensure you have the following setup correctly.

---

## Git Configuration (CRITICAL)

### Required GitHub Account

This project uses a **single GitHub account** for all contributions:

| Field | Value |
|-------|-------|
| **Email** | `ashusoni.20010121@gmail.com` |
| **Name** | `Ashu Soni` |
| **GitHub Username** | Associated with the above email |

---

### Pre-Work Checklist

**Before starting ANY work, verify your Git configuration:**

```bash
# Navigate to the project directory
cd E:/ML_WORK/ML_WORK/SafeRide-V2

# Check current Git configuration
git config user.email
git config user.name

# Expected output:
# ashusoni.20010121@gmail.com
# Ashu Soni
```

### If Configuration is Wrong

If the email/name doesn't match, set it for this repository:

```bash
# Set for this repository only (recommended)
cd E:/ML_WORK/ML_WORK/SafeRide-V2
git config user.email "ashusoni.20010121@gmail.com"
git config user.name "Ashu Soni"

# Verify the change
git config user.email
git config user.name
```

### Why This Matters

- All commits should be attributed to the correct account
- GitHub contributions graph will reflect properly
- Repository permissions are tied to this account
- Avoids authentication issues when pushing

---

## Development Workflow

### 1. Branch Naming Convention

```
feature/    - New features (e.g., feature/audio-capture)
bugfix/     - Bug fixes (e.g., bugfix/websocket-reconnect)
hotfix/     - Urgent production fixes
docs/       - Documentation updates
refactor/   - Code refactoring
test/       - Test additions/modifications
```

### 2. Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code restructuring
- `test`: Tests
- `chore`: Maintenance

**Examples:**
```bash
git commit -m "feat(pipeline): add TEN VAD integration"
git commit -m "fix(mobile): resolve audio capture memory leak"
git commit -m "docs(api): update WebSocket protocol documentation"
```

### 3. Pull Request Process

1. Create feature branch from `main`
2. Make changes with proper commits
3. Push branch to origin
4. Create Pull Request
5. Self-review the changes
6. Merge to `main`

---

## Development Environment Setup

### Required Tools

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Backend development |
| Node.js | 18+ | Build tools |
| Flutter | 3.16+ | Mobile development |
| Docker | 24+ | Containerization |
| Git | 2.40+ | Version control |

### Setup Commands

```bash
# Clone repository (if not already)
git clone https://github.com/YOUR_USERNAME/SafeRide-V2.git
cd SafeRide-V2

# Verify Git config FIRST
git config user.email  # Should show: ashusoni.20010121@gmail.com

# Backend setup
cd backend
python -m venv venv
source venv/Scripts/activate  # Windows
pip install -r requirements.txt

# Mobile setup
cd ../mobile
flutter pub get

# Start development environment
cd ..
docker-compose up -d
```

---

## Code Style

### Python (Backend)

- Follow PEP 8
- Use Black for formatting
- Use isort for imports
- Use flake8 for linting
- Type hints required

```bash
# Format code
black src/
isort src/

# Lint code
flake8 src/
mypy src/
```

### Dart (Mobile)

- Follow Dart style guide
- Use `dart format`
- Use `flutter analyze`

```bash
# Format code
dart format lib/

# Analyze code
flutter analyze
```

---

## Testing

### Running Tests

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=src

# Mobile tests
cd mobile
flutter test
```

### Test Coverage Requirements

| Component | Minimum Coverage |
|-----------|------------------|
| Backend | 80% |
| Mobile | 70% |

---

## Questions?

If you have any questions about contributing, please reach out to:
- **Email:** ashusoni.20010121@gmail.com

---

*Remember: Always verify `git config user.email` before starting work!*
