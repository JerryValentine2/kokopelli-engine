# Kokopelli Trainer v1.3

A Mercury AI-first mathematics learning application with contract-driven tutoring, runtime behavioral validation, and a Vertex AI / Gemini runtime.

Version 1.3 replaces the OpenAI adapter with the Mercury-standard Google Cloud runtime. It uses Gemini through Vertex AI and authenticates with Application Default Credentials, including the Cloud Run service account. No OpenAI API key is used.

## Local Run

Authenticate with Google Cloud Application Default Credentials, then:

```cmd
cd application
set GOOGLE_CLOUD_PROJECT=harmonia-dev-20260204
set VERTEX_LOCATION=us-central1
set VERTEX_MODEL=gemini-2.5-flash
pip install -r requirements.txt
py app.py
```

Open `http://localhost:8080`.

## Validation

From the package root:

```cmd
py validation\test_app.py
py validation\test_behavior.py
```


## Version 1.3 Behavioral Correction

Version 1.3 corrects the BEH-003 initial teaching sequence. The runtime now requires Definition, Essential terminology, and Example before the first Socratic question. The browser also displays `brief_explanation` before `learner_message`, so the learner can actually see the concept introduction returned by the AI. Behavioral validation rejects responses that omit or reorder the required introduction sections.
