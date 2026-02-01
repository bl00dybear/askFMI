# Documentație CI/CD - AskFMI

## 1. Arhitectură și Environment-uri

Sistemul este proiectat pe o arhitectură distribuită, utilizând două environment-uri distincte: mediul local de dezvoltare și mediul de producție pe Google Cloud Platform (GCP).

### 1.1 Development (Local)

**Configurare:**
Mediul local rulează toate serviciile pe o singură mașină, folosind Docker Compose pentru orchestrate.
- **Frontend:** Accesibil la `http://localhost:3000` (React cu Hot Reload).
- **Backend:** Accesibil la `http://localhost:8080`.
- **Database:** PostgreSQL expus pe portul 5432.
- **AI Service:** Rulează pe GPU(RTX3080), accesibil la `http://localhost:8000`.

**Caracteristici:**
- Toate containerele împart o rețea comună Docker (`askfmi_net`).
- Volumele sunt montate local pentru a permite modificarea codului în timp real.

---

### 1.2 Production (Google Cloud)

În producție, aplicația este decuplată pe **două noduri fizice** pentru izolare.

#### Nod 1: Web & Database
Găzduiește componentele "ușoare" ale aplicației.
- **Frontend:** Servit de Nginx, care acționează și ca Reverse Proxy.
- **Backend:** Spring Boot API.
- **Database:** PostgreSQL cu date persistente pe disk-ul VPS-ului.

#### Nod 2: AI Computing (GPU)
Dedicat procesării intensive, echipat cu hardware specializat (NVIDIA T4).
- **AI Core:** API FastAPI care rulează modelul LLM (Mistral 7B).
- **Crawler:** Serviciu asincron de colectare a datelor.
- **Runtime:** Utilizează `nvidia-container-runtime` pentru acces direct la placa video.

**Environment Variables:**
Secretele (parole DB, chei API, chei SSH) sunt stocate criptat în GitHub Secrets și injectate în containere doar la momentul deployment-ului.

---

## 2. Diferențe Tehnice între Medii

| Aspect | Development | Production |
|--------|-------------|------------|
| **Routing API** | Frontend-ul apelează direct `http://localhost:8080`. | Nginx interceptează cererile către `/api` și le rutează intern către backend, eliminând problemele CORS. |
| **Gestiune Date** | Modelele AI și datele sunt citite din foldere locale. | Modelele și datele RAG sunt stocate pe volume persistente (`/home/sebi/askfmi-gpu/...`) și partajate între containere. |
| **Networking** | Rețea internă simplă. | Comunicare inter-server securizată. Backend-ul (Nod 1) apelează LLM-ul (Nod 2) prin IP public. |
| **Resurse** | Limitate de laptop-ul de dezvoltare. | Resurse dedicate; Nodul 2 are rezervare exclusivă de GPU. |

---

## 3. Pipeline CI (Integrare Continuă)

Procesul de CI este automatizat prin GitHub Actions și este împărțit în două fluxuri paralele pentru a reduce timpul de execuție.

### 3.1 Website Workflow (`deploy.yml`)
Declanșat la modificări în `backend/` sau `frontend/`.
1.  **Testare:** Compilează proiectul Spring Boot și rulează testele unitare (fără a necesita o bază de date reală).
2.  **Build:** Creează imaginile Docker optimizate pentru producție.
3.  **Push:** Urcă imaginile pe Docker Hub cu tag-ul `latest`.

### 3.2 GPU Workflow (`deploy-gpu.yml`)
Declanșat la modificări în `ai-core-fastapi/` sau `crawler/`.
1.  **Testare:** Instalează dependențele Python și validează integritatea codului (`pytest`).
2.  **Build:** Construiește imaginile pentru AI Core și Crawler (inclusiv drivere CUDA).
3.  **Push:** Publică artefactele pe Docker Hub.

---

## 4. Pipeline CD (Deployment Continuu)

Deployment-ul se realizează prin conectare SSH securizată la serverele VPS.

**Mecanism:**
1.  GitHub Actions copiază fișierele de configurare actualizate (`docker-compose.prod.yml`) pe server.
2.  Se execută un script la distanță care:
    - Autentifică Docker Client-ul.
    - Descarcă (pull) noile imagini create în pasul de CI.
    - Recreează containerele (`docker compose up -d`), asigurând zero downtime pentru serviciile care permit rolling updates sau downtime minim pentru celelalte.

**Particularități GPU:**
Pentru Nodul 2, scriptul de deploy verifică prezența driverelor NVIDIA și mapează volumele externe pentru LLM, evitând descărcarea lor repetată la fiecare deploy.

---

## 5. Strategie de Rollback

În cazul unei erori critice în producție, revenirea la o versiune stabilă se face simplu:
1.  În interfața GitHub Actions, se identifică ultimul workflow executat cu succes.
2.  Se utilizează funcția **"Re-run jobs"**.
3.  Pipeline-ul va redeploia imaginile și configurațiile asociate acelui commit stabil, suprascriind versiunea problematică.
