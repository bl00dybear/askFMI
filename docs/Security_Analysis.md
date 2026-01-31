# Security Analysis

## Main Security Risks

### 1. Authentication & Authorization

**Risk:** Weak password storage or JWT token theft
**Impact:** Attackers could access user accounts and conversation history
**Likelihood:** Medium (common attack vector)

**Current protection:**
- Passwords hashed with BCrypt (salt rounds = 10)
- JWT tokens signed with HS256
- Tokens stored in localStorage (potential XSS risk)

**Remaining vulnerabilities:**
- localStorage tokens can be stolen via XSS
- No refresh token mechanism (tokens last 24 hours)
- No rate limiting on login endpoint

---

### 2. Injection Attacks

**Risk:** SQL injection or XSS attacks
**Impact:** Data theft or user session hijacking
**Likelihood:** Low (frameworks provide protection)

**Current protection:**
- JPA uses parameterized queries (prevents SQL injection)
- React auto-escapes JSX content (prevents XSS)
- Input validation on all API endpoints

**Remaining vulnerabilities:**
- No explicit input sanitization library
- No CSP (Content Security Policy) headers

---

### 3. Data Exposure

**Risk:** Sensitive information leaked in logs or API responses
**Impact:** Privacy breach, GDPR violation
**Likelihood:** Medium

**Current protection:**
- Passwords never included in API responses
- Database credentials in .env file (not committed)
- CORS configured to allow only frontend origin

**Remaining vulnerabilities:**
- Error messages might expose stack traces
- No encryption for data at rest (database)
- AI service receives full conversation history

---

### 4. Session Management

**Risk:** Session fixation or token reuse
**Impact:** Unauthorized access to user accounts
**Likelihood:** Low

**Current protection:**
- Stateless JWT (no server-side session)
- Token expiration after 24 hours
- Logout clears localStorage

**Remaining vulnerabilities:**
- No token blacklist (revoked tokens still work until expiration)
- No detection of concurrent sessions
- No "logout everywhere" functionality

---

### 5. Dependency Vulnerabilities

**Risk:** Third-party libraries with known CVEs
**Impact:** Various (depends on vulnerability)
**Likelihood:** Medium (npm has many dependencies)

**Current protection:**
- Use latest versions of major frameworks
- Gradle/npm dependency resolution

**Remaining vulnerabilities:**
- No automated dependency scanning
- No Dependabot alerts configured

---

### 6. API Rate Limiting

**Risk:** DoS attacks or brute force login attempts
**Impact:** Service unavailable or account takeover
**Likelihood:** High (easy to execute)

**Current protection:**
- None currently implemented

**Remaining vulnerabilities:**
- No rate limiting on any endpoint
- No CAPTCHA on login/register
- No IP-based blocking

---

### 7. AI Service Security

**Risk:** Prompt injection or data poisoning
**Impact:** Malicious responses or model corruption
**Likelihood:** Medium

**Current protection:**
- AI service runs separately (isolated)
- User queries are not used for fine-tuning

**Remaining vulnerabilities:**
- No input filtering for prompt injection
- AI responses not sanitized before display
- No audit log of queries

---

## Security Tactics

### 1. Improve Authentication

**What we do:**
- Use BCrypt for password hashing (already implemented)
- Generate JWT tokens with expiration (already implemented)

**What we should add:**
- **HttpOnly cookies** instead of localStorage (prevents XSS token theft)
- **Refresh tokens** (short-lived access tokens + long-lived refresh tokens)
- **Rate limiting** on login endpoint (max 5 attempts per minute)
- **Password strength requirements** (min 8 chars, upper+lower+digit)

**How to implement:**
```java
// In SecurityConfig.java, add rate limiting filter
@Bean
public RateLimitingFilter rateLimiter() {
    return new RateLimitingFilter(5, 60); // 5 requests per 60 seconds
}
```

---

### 2. Prevent Injection Attacks

**What we do:**
- Use JPA parameterized queries (already implemented)
- React auto-escapes content (already implemented)

**What we should add:**
- **Input validation library** (Hibernate Validator already included)
- **CSP headers** to prevent XSS
- **Sanitize AI responses** before rendering

**How to implement:**
```java
// Add CSP header in SecurityConfig
http.headers()
    .contentSecurityPolicy("default-src 'self'; script-src 'self'");
```

---

### 3. Protect Sensitive Data

**What we do:**
- Don't expose passwords in API responses (already implemented)
- Use environment variables for secrets (already implemented)

**What we should add:**
- **Encrypt database** at rest (PostgreSQL TDE)
- **Remove stack traces** from production error responses
- **Audit logging** for sensitive operations

**How to implement:**
```java
// In exception handler, hide stack traces in production
if (!environment.equals("development")) {
    return ResponseEntity.status(500).body("Internal error");
}
```

---

### 4. Improve Session Security

**What we do:**
- Use JWT with expiration (already implemented)

**What we should add:**
- **Token blacklist** in Redis (store revoked tokens)
- **Detect concurrent sessions** (track device fingerprint)
- **Force logout** on password change

**How to implement:**
```java
// Store revoked tokens in Redis
@Service
public class TokenBlacklistService {
    @Autowired RedisTemplate<String, String> redis;
    
    public void revokeToken(String token) {
        redis.opsForValue().set(token, "revoked", 24, TimeUnit.HOURS);
    }
}
```

---

### 5. Monitor Dependencies

**What we do:**
- Use Gradle/npm for dependency management (already implemented)

**What we should add:**
- **Enable Dependabot** on GitHub (free, automatic PR for updates)
- **Run OWASP Dependency Check** in CI pipeline
- **Audit npm packages** before adding new ones

**How to implement:**
```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "gradle"
    directory: "/backend"
    schedule:
      interval: "weekly"
  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
```

---

### 6. Add Rate Limiting

**What we should add:**
- **Spring Boot rate limiter** (bucket4j library)
- **Nginx rate limiting** (if using reverse proxy)
- **CAPTCHA** on login page (reCAPTCHA)

**How to implement:**
```java
// Add dependency in build.gradle
implementation 'com.github.vladimir-bukhtoyarov:bucket4j-core:7.6.0'

// Create rate limiting filter
@Component
public class RateLimitFilter extends OncePerRequestFilter {
    private final Bucket bucket = Bucket4j.builder()
        .addLimit(Bandwidth.simple(100, Duration.ofMinutes(1)))
        .build();
    
    @Override
    protected void doFilterInternal(HttpServletRequest request, 
                                    HttpServletResponse response, 
                                    FilterChain filterChain) {
        if (bucket.tryConsume(1)) {
            filterChain.doFilter(request, response);
        } else {
            response.setStatus(429); // Too Many Requests
        }
    }
}
```

---

### 7. Secure AI Service

**What we should add:**
- **Input sanitization** for prompts (remove special characters)
- **Output sanitization** for AI responses (check for malicious content)
- **Query audit log** (store all queries for review)

**How to implement:**
```python
# In rag_pipeline.py
def sanitize_query(query: str) -> str:
    # Remove special characters that could break prompts
    return re.sub(r'[^\w\s\?\.]', '', query)

def query_rag(query, retriever, pipe):
    clean_query = sanitize_query(query)
    # ... rest of the code
```

---

## Priority List

Based on likelihood and impact, here's what to fix first:

1. **High priority:**
   - Add rate limiting (prevents brute force)
   - Enable Dependabot (automatic security updates)
   - Move JWT to HttpOnly cookies (prevents XSS token theft)

2. **Medium priority:**
   - Add CSP headers (extra XSS protection)
   - Implement token blacklist (better logout)
   - Remove stack traces from errors (info disclosure)

3. **Low priority:**
   - Database encryption at rest (compliance)
   - Audit logging (forensics)
   - AI response sanitization (edge case)

---

## Testing Security

We test security features with:
- **Unit tests** for password hashing and JWT validation
- **Integration tests** for authentication flow
- **Manual testing** with tools like Burp Suite or OWASP ZAP

Example test:
```java
@Test
public void testPasswordIsHashed() {
    User user = new User("test", "test@test.com", "password123");
    userService.register(user);
    
    // Password should be hashed, not stored in plaintext
    assertNotEquals("password123", user.getPassword());
    assertTrue(passwordEncoder.matches("password123", user.getPassword()));
}
```

---

## Security Checklist

- [x] Passwords hashed with BCrypt
- [x] JWT tokens with expiration
- [x] CORS configured
- [x] SQL injection prevented (JPA)
- [x] XSS prevented (React escaping)
- [ ] Rate limiting
- [ ] HttpOnly cookies
- [ ] CSP headers
- [ ] Token blacklist
- [ ] Dependency scanning
- [ ] Input validation
- [ ] Audit logging

We're addressing the critical issues first and will add more security layers over time.
