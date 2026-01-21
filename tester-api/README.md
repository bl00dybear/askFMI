# tester-api mock ai simulator

lightweight mock api that simulates the ai core fastapi for frontend development and testing.

## what it does

- mimics the real ai core api interface exactly
- returns random lorem ipsum text in romanian about fmi
- adds random delay (2-10 seconds) to simulate ai processing time
- varies response length (30-400 words) to test ui rendering

## why use this

- instant startup (no model loading)
- no gpu/heavy dependencies required
- perfect for frontend development
- realistic response timing for ux testing

## installation

```bash
cd tester-api
pip install -r requirements.txt
```

## running the mock api

```bash
python main.py
```

or with uvicorn directly:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

api will be available at: `http://localhost:8000`

## api endpoint

### POST /query

**request:**
```json
{
  "query": "Când sunt admiterile?"
}
```

**response:**
```json
{
  "answer": "Lorem ipsum text about fmi... (random length)"
}
```

**timing:** random delay between 2-10 seconds

## switching between mock and real ai

both apis run on port 8000 with identical interfaces.

**to use mock api:**
```bash
cd tester-api
python main.py
```

**to use real ai:**
```bash
cd ai-core-fastapi
python main.py
```

frontend code doesn't need any changes - just start the api you want to use.

## testing from command line

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "test question"}'
```

## notes

- cors enabled for `http://localhost:3000` (frontend)
- response is always in romanian to match real ai behavior
- lorem ipsum uses actual fmi-related sentences for realism
