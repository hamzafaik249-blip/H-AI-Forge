# H&AI Forge V6 — Integrated Arduino Workspace

This package combines the app with the Arduino knowledge structures extracted from `Untitled0.ipynb`.

## Files
- `app.py` — Gradio application, combined create-account/sign-in screen, free weekly quota, developer panel, manual cash-plan activation, Arduino code generation, code explanation, and integrated knowledge library.
- `requirements.txt` — required Python package.
- `render.yaml` — Render deployment blueprint.

## Run locally
```bash
python -m pip install -r requirements.txt
```
Set `DEVELOPER_EMAIL` to the developer email you control, then run:
```bash
python app.py
```
Open `http://127.0.0.1:7860`.

## Publish a browser link with Render
1. Create a GitHub repository and upload the three project files.
2. Open Render and create a new **Web Service** connected to that repository (or use the Blueprint option with `render.yaml`).
3. Build command: `pip install -r requirements.txt`
4. Start command: `python app.py`
5. Add environment variable `DEVELOPER_EMAIL` with your developer email.
6. Deploy. Render will give the service a public `https://...onrender.com` address.

## Important
- Render's free web services sleep after 15 minutes of inactivity and can take about a minute to wake.
- A free Render service has an ephemeral filesystem. SQLite account and usage data may be lost on sleep, restart, or redeploy. This build is suitable for a prototype/demo, not real paying customers. Before real launch, migrate account/usage storage to a persistent database and configure backups.
- Developer-panel notifications are in-app event records (signups/logins); this version does not send email or phone push notifications.
- Cash subscriptions are activated manually in the developer panel; there is no online payment processing.
- The generator uses deterministic local rules and the imported knowledge base. It is not a general-purpose AI model, compiler, or hardware simulator. Verify the selected board, modules, pinouts, power requirements, and wiring before connecting hardware.
- Never put passwords, Gmail credentials, or API keys in source code or a public repository.
