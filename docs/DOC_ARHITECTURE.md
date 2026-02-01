# Descriere Arhitecturală

## 1. Sinteza produsului rezultat

**askFMI** este un asistent academic inteligent (secretariat), dezvoltat sub forma unei aplicații distribuite, care centralizează și procesează informațiile oficiale ale Facultății de Matematică și Informatică.

Față de propunerea inițială (scraping total al site-ului), produsul final a rafinat această strategie. Am realizat că un crawling complet aduce foarte multe date redundante sau inutile ("zgomot"), așa că livrabilul final se concentrează pe extragerea selectivă și inteligentă doar a secțiunilor esențiale din site-ul facultății. Sistemul utilizează o arhitectură **RAG (Retrieval-Augmented Generation)** complet funcțională, cu un pipeline de date automatizat.

## 2. Descriere folosind diagrame C4

Pentru a documenta arhitectura, am utilizat modelul C4, detaliind sistemul de la nivel de context până la nivel de componentă.

### Context Diagram

---

<img src="./images/context.svg" alt="C4 System Context Diagram for askFMI">

### Container Diagram

---

<img src="./images/container.svg" alt="C4 Container Diagram for askFMI">

### Component Diagram

---

<img src="./images/component.svg" alt="C4 Component Diagram for askFMI API Application">

## 3. Cerințe Non-funcționale și Soluții Arhitecturale

Pentru a asigura calitatea sistemului, am identificat o serie de cerințe non-funcționale (NFR) critice și am implementat soluții arhitecturale specifice pentru a le rezolva.

### 3.1. Scalabilitate

Sistemul trebuie să suporte accesări simultane numeroase, în special în perioadele de vârf (admitere, sesiune).

- **Soluție:** Am adoptat o arhitectură bazată pe **microservicii containerizate**. Serviciul de AI (RAG Core) este stateless, ceea ce permite scalarea orizontală (pornirea mai multor instanțe ale containerului Python) pentru a procesa mai multe query-uri simultan, fără a fi nevoie să replicăm și logica de autentificare sau baza de date relațională.

### 3.2. Performanță (Latență scăzută)

Modelele LLM au o latență intrinsecă în generarea textului, ceea ce poate afecta experiența utilizatorului.

- **Soluție:** Am optimizat etapa de "Retrieval" folosind o **Bază de Date Vectorială (ChromaDB)**. Aceasta permite găsirea documentelor relevante în milisecunde, reducând timpul total al pipeline-ului înainte ca datele să ajungă la LLM.

### 3.3. Securitate

Protejarea istoricului conversațiilor și a datelor de autentificare este prioritară.

- **Soluție:** Utilizăm **autentificare bazată pe token-uri JWT (JSON Web Tokens)** gestionată de Spring Security. Arhitectura este stateless din punct de vedere al sesiunii HTTP: nicio cerere către API nu este procesată fără validarea semnăturii token-ului, asigurând că un utilizator poate accesa doar propriul istoric.

### 3.4. Interoperabilitate

Echipa de dezvoltare utilizează un stack tehnologic eterogen (Java pentru Backend, Python pentru AI, JavaScript pentru Frontend).

- **Soluție:** Am standardizat comunicarea între toate componentele prin **API-uri RESTful folosind formatul JSON**. Această decizie decuplează implementarea internă a serviciilor de interfața lor publică, permițând fiecărei echipe să lucreze în limbajul nativ fără probleme de integrare.

### 3.5. Portabilitate

Sistemul trebuie să ruleze identic pe diverse medii (local, server, mașina de prezentare), eliminând problemele de compatibilitate și configurare manuală.

- **Soluție:** Am utilizat **Docker** și **Docker Compose** pentru a containeriza toate serviciile (Backend, Frontend, AI, Baze de date). Aceasta garantează un mediu de execuție izolat și replicabil, permițând pornirea întregii infrastructuri cu o singură comandă, indiferent de sistemul de operare gazdă.

### 3.6. Mentenabilitate

Codul trebuie să fie ușor de înțeles, de modificat și de extins de către viitori studenți sau dezvoltatori.

- **Soluție:** Am forțat o **separare strictă a codului** pe domenii de activitate (Backend vs. AI). Structura modulară și clar definită facilitează înțelegerea proiectului și permite dezvoltarea independentă a componentelor.
