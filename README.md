# Local AI-Powered CRUD API

A Python backend built with **FastAPI**, **SQLite**, and a local **Llama model through Ollama**. It provides CRUD operations for notes, saves AI question-and-answer history, and includes a Linux `systemd` service file.

## Features

- Create, read, update, and delete notes.
- Ask a local Llama model through Ollama at `POST /ai/ask`.
- Save AI questions and answers in SQLite.
- View and delete saved AI Q&A history.
- Interactive API documentation at `/docs`.
- Run the API as a background Linux service using systemd.

## Requirements

- Ubuntu on WSL2 (Windows 11)
- Python 3, pip, and venv
- Ollama and the `llama3.2` model
- systemd enabled in WSL

## 1. Install Ollama and download the model

In Ubuntu:

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2
```

Check the model:

```bash
ollama list
```

If the Ollama installer does not leave the server running, start it in a separate Ubuntu terminal:

```bash
ollama serve
```

Keep that terminal open while testing. In another Ubuntu terminal, continue below.

## 2. Set up the project

```bash
mkdir -p ~/local-ai-crud
cd ~/local-ai-crud
```

Copy the project files into this folder, preserving the `app/` and `systemd/` directories. Then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Run the API for testing

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open this address in your Windows browser:

- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

Stop the foreground server with `Ctrl+C`.

## 4. Test the API

Use the Swagger page at `http://localhost:8000/docs`.

Suggested test sequence:

1. `POST /notes` with:
   ```json
   {"title":"First note","content":"This is my project test note."}
   ```
2. `GET /notes` to view notes.
3. `PUT /notes/1` with:
   ```json
   {"content":"Updated project test note."}
   ```
4. `DELETE /notes/1` to delete the note.
5. `POST /ai/ask` with:
   ```json
   {"question":"Explain what a REST API is in two sentences."}
   ```
6. `GET /ai/history` to view saved questions and answers.

The AI endpoint requires Ollama to be running and `llama3.2` to be downloaded.

## 5. Configure the systemd service

This project includes `systemd/local-ai-crud.service`. It assumes:

- Linux username: `kavya`
- Project directory: `/home/kavya/local-ai-crud`
- Virtual environment: `/home/kavya/local-ai-crud/.venv`

If your username or folder is different, edit the `User`, `WorkingDirectory`, `DATABASE_PATH`, and `ExecStart` values before installing.

Copy and enable the service:

```bash
sudo cp systemd/local-ai-crud.service /etc/systemd/system/local-ai-crud.service
sudo systemctl daemon-reload
sudo systemctl enable --now local-ai-crud
```

Check status and logs:

```bash
systemctl status local-ai-crud
journalctl -u local-ai-crud -n 50 --no-pager
```

Restart test:

```bash
sudo systemctl restart local-ai-crud
systemctl is-active local-ai-crud
```

Expected active status: `active`.

If Ollama is not available when the API receives an AI request, `/ai/ask` returns a helpful error. Start Ollama separately as shown above.

## API endpoint summary

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Welcome message |
| GET | `/health` | Health check |
| POST | `/notes` | Create a note |
| GET | `/notes` | List notes |
| GET | `/notes/{note_id}` | Get one note |
| PUT | `/notes/{note_id}` | Update a note |
| DELETE | `/notes/{note_id}` | Delete a note |
| POST | `/ai/ask` | Ask local Llama and save Q&A |
| GET | `/ai/history` | List saved Q&A |
| DELETE | `/ai/history/{history_id}` | Delete one Q&A record |

## Five screenshots to capture for submission

Take your own screenshots after running the project. Do not use sample or fabricated screenshots.

1. Ubuntu terminal showing the installed Ollama model (`ollama list`).
2. FastAPI Swagger page showing the API endpoints (`http://localhost:8000/docs`).
3. Successful note creation and note listing.
4. Successful `/ai/ask` response and saved `/ai/history`.
5. `systemctl status local-ai-crud` showing the service running.

## GitHub submission

Create a **public** GitHub repository, for example `local-ai-crud-api`. Upload this project code, service file, and README. Do not upload `.venv/`, `project.db`, passwords, or private information. After testing and adding your five screenshots, paste the public repository URL into your course submission form.

## Troubleshooting

- **Ollama connection error:** Check `ollama list`; start the Ollama server with `ollama serve` if needed.
- **Port 8000 already in use:** Stop the other server or change the port in the run command and service file.
- **Service fails:** Check `journalctl -u local-ai-crud -n 50 --no-pager` and verify the paths in the service file.
- **systemd not running:** In Ubuntu, check `systemctl is-system-running`. WSL systemd support must be enabled in `/etc/wsl.conf` if unavailable.
