from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import random
import asyncio

app = FastAPI()

# enable cors for frontend access on port 3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

# lorem ipsum text pool with various sentence structures
lorem_sentences = [
    "Facultatea de Matematică și Informatică oferă programe de studii de licență și masterat în diverse domenii.",
    "Admiterea se desfășoară în două sesiuni: una de vară și una de toamnă.",
    "Secretariatul studenților este deschis de luni până vineri între orele 09:00 și 16:00.",
    "Pentru mai multe informații, vă rugăm să consultați site-ul oficial al facultății.",
    "Biblioteca oferă resurse vaste pentru studenți și cadre didactice.",
    "Cursurile încep în mod tradițional în prima săptămână din octombrie.",
    "Taxa de școlarizare variază în funcție de programul de studii ales.",
    "Burse sunt disponibile pentru studenții cu rezultate academice deosebite.",
    "Activități extracurriculare sunt organizate pe tot parcursul anului academic.",
    "Profesorii sunt disponibili pentru consultații în programul afișat pe ușa biroului.",
    "Examenele de finalizare a studiilor se desfășoară conform calendarului aprobat.",
    "Studenții au acces la laboratoare moderne și echipamente de cercetare.",
    "Programele de schimb internațional sunt încurajate și susținute financiar.",
    "Cafeteria oferă meniuri variate la prețuri accesibile pentru comunitatea academică.",
    "Asociațiile studențești organizează evenimente și conferințe regulate.",
    "Sala de sport este disponibilă pentru toți membrii comunității universitare.",
    "Perioada de înscriere pentru cursuri opționale este în prima săptămână a semestrului.",
    "Doctorandul poate aplica pentru finanțare prin diverse programe de cercetare.",
    "Cadrele didactice publică materiale de curs pe platforma educațională.",
    "Absențele nemotivate pot afecta nota finală conform regulamentului intern.",
]

def generate_lorem_ipsum(min_words=50, max_words=500):
    # randomly select how many words to generate
    target_words = random.randint(min_words, max_words)
    
    response = []
    current_words = 0
    
    # build response from random sentences until we reach target word count
    while current_words < target_words:
        sentence = random.choice(lorem_sentences)
        response.append(sentence)
        current_words += len(sentence.split())
    
    return " ".join(response)

@app.post("/query")
async def query_endpoint(payload: QueryRequest):
    # simulate ai processing time with random delay between 2-6 seconds
    delay = random.uniform(2.0, 6.0)
    await asyncio.sleep(delay)
    
    # generate response with random length
    answer = generate_lorem_ipsum(
        min_words=random.randint(30, 100),
        max_words=random.randint(150, 400)
    )
    
    # return same response format as real ai core
    return {"answer": answer}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
