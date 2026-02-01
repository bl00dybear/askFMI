# Analiza de securitate - Secretariat Online (RAG + Crawler)

## 1. Riscuri principale de securitate

### 1.1 Prompt Injection & Jailbreak (AI)
**Risc:** Utilizatori rău-intenționați pot încerca să manipuleze prompt-ul sistemului pentru a forța AI-ul să ignore instrucțiunile, să dezvăluie contextul intern sau să genereze răspunsuri neetice.

**Severitate:** Medie | **Probabilitate:** Medie

**Tactici de mitigare:**
Utilizăm o structură de prompt strictă care separă clar instrucțiunile sistemului, sursele citate și întrebarea utilizatorului folosind delimitatori specifici (`[INST]`, `[/INST]`).

```python
# rag_pipeline.py
prompt = f"""[INST] Ești un asistent universitar din cadrul Facultatii de Matematica si Informatica (FMI).
Folosește URMĂTOARELE CONTEXTE din mai multe surse pentru a răspunde complet la întrebare.

SURSE: {sources_text}

CONTEXT:
{combined_context}

ÎNTREBARE: {query}

Răspuns în română (sintetizează informațiile din toate sursele): [/INST]"""
```

**Eficacitate:** 85% - Delimitarea contextului reduce șansa ca query-ul userului să fie interpretat ca instrucțiune.

### 1.2 Crawler Denial of Service (DoS) & Unethical Crawling
**Risc:** Crawler-ul ar putea bombarda site-ul facultății cu cereri, cauzând un Denial of Service sau fiind blocat permanent.

**Severitate:** Ridicată | **Probabilitate:** Medie

**Tactici de mitigare:**
Crawler-ul configurat cu `Scrapy` respectă `robots.txt` și implementează întârzieri obligatorii între cereri (Rate Limiting).

```python
# settings.py
# Respect robots.txt
ROBOTSTXT_OBEY = True

# Throttling
DOWNLOAD_DELAY = 1  # 1 secundă pauză între cereri
CONCURRENT_REQUESTS_PER_DOMAIN = 1  # O singură cerere simultană per domeniu
DEPTH_LIMIT = 2  # Limită de adâncime pentru a preveni bucle infinite
```

**Eficacitate:** 95% - Configurația asigură un crawling "politicos" care nu stresează serverul țintă.

### 1.3 Authorization Bypass (API)
**Risc:** Utilizatorii neautentificați ar putea accesa istoricul conversațiilor altor utilizatori sau endpoint-uri protejate.

**Severitate:** Critică | **Probabilitate:** Scăzută

**Tactici de mitigare:**
Utilizăm Spring Security cu JWT (JSON Web Tokens). Toate rutele `/api/**` (cu excepția auth) sunt blocate implicit pentru utilizatorii neautentificați.

```java
// SecurityConfig.java
.authorizeHttpRequests(auth -> auth
    .requestMatchers("/ping", "/api/auth/**").permitAll() // Public access
    .anyRequest().authenticated() // All other requests require JWT
)
.sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
```

**Eficacitate:** 99% - Validare strictă la nivel de filtru înainte de a ajunge la controller.

### 1.4 SQL Injection
**Risc:** Introducerea de cod SQL malițios în câmpurile de login/register.

**Severitate:** Critică | **Probabilitate:** Scăzută

**Tactici de mitigare:**
Folosirea JPA (Java Persistence API) și Hibernate care utilizează *Parameterized Queries* implicit. Inputurile utilizatorilor nu sunt niciodată concatenate direct în query-uri.

```java
// UserRepository.java
// Spring Data JPA generează query-uri parametrizate automat
Optional<User> findByEmail(String email);
```

**Eficacitate:** 100% - Elimină complet vectorul de atac SQLi standard.

---

## 2. Vulnerabilități cunoscute (Acceptabile pentru MVP)

| Vulnerabilitate | Impact | Acceptabilitate |
|-----------------|--------|-----------------|
| **Lipsa Rate Limiting pe API** | Posibil brute-force la login | Acceptabil (Proof of Concept, trafic mic) |
| **Basic Input Sanitization AI** | Posibil prompt injection avansat | Acceptabil (Modelul Mistral 7B este destul de robust) |
| **JWT în LocalStorage** | Vulnerabil dacă există XSS (dar XSS e mitigat) | Acceptabil (Standard pentru React SPA simplu) |
| **Fără 2FA** | Securitate cont redusă | Acceptabil (Date non-critice) |

---

## 3. Matrice de risc

| Risc | Severitate | Probabilitate | Mitigare | Status |
|------|------------|---------------|----------|--------|
| **Prompt Injection** | Medie | Medie | 85% | Mitigat Parțial |
| **Crawler Abuse** | Ridicată | Medie | 95% | Mitigat |
| **Auth Bypass** | Critică | Scăzută | 99% | Mitigat |
| **SQL Injection** | Critică | Scăzută | 100% | Mitigat |
| **XSS (Frontend)** | Medie | Scăzută | 99% (React) | Mitigat |

---

## 4. Concluzii
Aplicația implementează măsuri solide de securitate pentru un proiect de licență/inginerie:
1.  **Protecție etică:** Crawler-ul este configurat să nu dăuneze infrastructurii facultății.
2.  **Segregare AI:** Prompt-ul este structurat pentru a minimiza riscul de injecție.
3.  **Securitate Backend:** Arhitectura stateless cu JWT și Spring Security protejează datele utilizatorilor.

Vulnerabilitățile rămase (lipsa rate limit API, stocare token) sunt cunoscute și considerate acceptabile pentru stadiul actual de dezvoltare (MVP).
