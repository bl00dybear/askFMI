# QA Testing Plan

## What We're Testing

The askFMI project has 3 main parts that need testing:
- Backend (Spring Boot API)
- Frontend (React app)
- AI Service (FastAPI + RAG)

We focus on the backend and frontend since they're the core of the application. The AI service is tested manually for now.

---

## Testing Goals

### Backend Testing
We test the Java API to make sure:
- User registration/login works correctly
- JWT tokens are generated and validated
- Conversations are saved properly
- Messages are stored in the right order
- API returns correct error codes when things fail

### Frontend Testing
We test the React UI to check:
- Components render without crashing
- Login form works and shows errors
- Chat messages display correctly
- API calls are made with the right data

### What Level of Testing
- **Unit tests** - test individual functions and classes
- **Integration tests** - test how parts work together (DB + API)
- **Component tests** - test React components in isolation

We don't have E2E tests yet because the AI service needs a GPU which GitHub Actions doesn't provide for free.

---

## How We Test (SDLC Context)

Our project follows agile development. We write tests as we build features.

The testing process:
1. Developer writes code
2. Developer writes tests for that code
3. Tests run locally before commit
4. Push to GitHub triggers automated tests
5. If tests fail, the commit is marked as broken
6. Fix the code and push again

This is called **continuous integration (CI)**. Every commit is automatically tested.

---

## Testing Methods We Use

### 1. Unit Testing
**What it is:** Testing small pieces of code in isolation.

**How we use it:**
- Backend: JUnit tests for services and utilities
- Frontend: Jest tests for React components

**Why:** Catches bugs early, makes refactoring safer.

**Example:** Testing that `JwtUtil.generateToken()` creates a valid JWT token.

### 2. Integration Testing
**What it is:** Testing how multiple components work together.

**How we use it:**
- Testing repository + database interactions
- Testing API endpoints with real HTTP requests

**Why:** Makes sure different parts of the system communicate correctly.

**Example:** Testing that saving a message also updates the conversation's `updated_at` timestamp.

### 3. Mocking
**What it is:** Creating fake versions of dependencies for testing.

**How we use it:**
- Mock the AI service in backend tests (so we don't need the real LLM)
- Mock axios in frontend tests (so we don't make real API calls)

**Why:** Tests run faster and don't depend on external services.

**Example:** Mock `AiService` to return a fake response instead of calling the real API.

### 4. Automated Testing (CI/CD)
**What it is:** Running tests automatically on every code change.

**How we use it:**
- GitHub Actions runs tests when code is pushed
- Tests must pass before merging pull requests

**Why:** Prevents broken code from entering the main branch.

### 5. Test Coverage Analysis
**What it is:** Measuring how much code is covered by tests.

**How we use it:**
- JaCoCo for Java backend
- Jest coverage for React frontend

**Why:** Helps find untested code that might have bugs.

**Target:** At least 60% coverage for critical paths (auth, chat logic).

---

## Test Results

### Backend Tests
Location: `backend/src/test/java/com/example/askfmi/`

Tests implemented:
- `JwtUtilTest` - token generation and validation
- `ChatServiceTest` - conversation and message handling
- `AuthControllerTest` - login/register endpoints

**Run command:**
```bash
cd backend
./gradlew test
```

**Results:**
- All tests passing locally
- Coverage: ~65% for service layer
- Known issue: Need more repository tests

### Frontend Tests
Location: `frontend/src/*.test.js`

Tests implemented:
- `AuthContext.test.js` - authentication state management
- `ChatArea.test.js` - message display and input
- `api.test.js` - axios interceptors

**Run command:**
```bash
cd frontend
npm test
```

**Results:**
- All tests passing
- Coverage: ~55% for components
- Known issue: Need to test Sidebar component

### CI/CD Pipeline
File: `.github/workflows/test.yml`

**What it does:**
1. Runs on every push and pull request
2. Sets up Java 21 and Node.js
3. Runs backend tests
4. Runs frontend tests
5. Reports results

**Results:**
- Pipeline runs in ~3 minutes
- Fails if any test fails
- Shows test coverage in workflow summary

---

## Issues Found During Testing

### Backend
1. **Issue:** ChatService didn't validate empty queries
   **Fix:** Added validation in ChatController
   **Test:** Added test case for empty query

2. **Issue:** JWT tokens didn't expire properly in tests
   **Fix:** Made expiration time configurable
   **Test:** Added test for token expiration

### Frontend
1. **Issue:** ChatArea crashed when API returned error
   **Fix:** Added error boundary and proper error handling
   **Test:** Added test for error states

2. **Issue:** Messages weren't scrolling to bottom
   **Fix:** Added useEffect hook for auto-scroll
   **Test:** Manual testing (hard to automate scroll behavior)

---

## What's Not Tested Yet

- AI service (needs GPU, manual testing only)
- Crawler (runs once a day, tested manually)
- Database migrations
- Performance testing
- Load testing

We plan to add more tests as the project grows.

---

## How to Run Tests

### Locally
```bash
# Backend
cd backend
./gradlew test

# Frontend
cd frontend
npm test
```

### With Coverage
```bash
# Backend
./gradlew test jacocoTestReport

# Frontend
npm test -- --coverage
```

### In CI (automatically)
Just push to GitHub. The workflow runs automatically.
