# Deploy DocAssist on Render + Vercel

These instructions describe the intended setup. The deployment itself has not been verified on your accounts. Both services and PostgreSQL may incur charges; review the prices before confirming. Do not upload sensitive documents until the deployed app has been secured, reviewed and tested.

## 1. Put the project on your own GitHub account

Create a new repository while signed in to GitHub. Upload the extracted project files, including `backend`, `frontend`, `render.yaml`, and this guide. Do **not** upload `backend/.env`, API keys, `db.sqlite3`, `node_modules` or `dist`. A `.gitignore` is included, but double-check what you upload. Commit using your own account to attribute your commit correctly.

## 2. Create the Render backend and database

1. In Render, create a **Blueprint** from your repository. Render reads the root `render.yaml`, which specifies a Django web service and PostgreSQL database. Review and change service/database plans if needed before confirming; the provided plans are paid.
2. Set the requested environment variables in Render's dashboard. Values marked secret stay on the server:
   - `OPENAI_API_KEY`: your OpenAI API key, entered only in Render. The OpenAI account/model must have access and sufficient credit; usage may cost money. Without it, the app retrieves passages but cannot generate answers.
   - `CSRF_TRUSTED_ORIGINS`: during initial setup, enter `https://placeholder.invalid`. You will replace this with your Vercel production URL in step 4.
3. The blueprint generates `DJANGO_SECRET_KEY`, connects `DATABASE_URL`, and sets production mode. Wait until the web service is live. Note its HTTPS service URL, such as `https://your-service.onrender.com` (the actual URL comes from your dashboard).
4. Visiting `<your-render-url>/api/status` should return JSON. It should say `llm_configured: true` if an API key is set; this does not prove that the key has credit or model access.

## 3. Deploy the Vercel frontend

1. In Vercel, import the same repository. Set **Root Directory** to `frontend` and choose the Vite framework if prompted.
2. Add the environment variable `BACKEND_URL`, with your exact Render HTTPS service URL as its value, for Production. Use only the origin, for example `https://your-service.onrender.com`, without a path or credentials. **Do not put the OpenAI key in Vercel.**
3. Deploy. Note the actual Vercel production URL, for example `https://your-app.vercel.app`.
4. The included `frontend/vercel.json` routes `/api/*` through the server-side proxy. The browser never needs the backend address or API key. This proxy has not yet been verified against a live Vercel deployment.

## 4. Finish CSRF setup and create an account

1. In Render's backend environment variables, replace `CSRF_TRUSTED_ORIGINS` with the **exact HTTPS Vercel URL** from step 3, without a trailing slash, such as `https://your-app.vercel.app`. For more than one authorized frontend, use comma-separated HTTPS origins. Redeploy/restart the backend to apply the change.
2. Open the Vercel app, choose **Create an account**, and use a unique username and a strong password. Anyone can register; public signups and model requests can incur costs.
3. The default limits are 10 AI-generation attempts per user per UTC day and 100 across the entire service. These can be changed with `LLM_DAILY_USER_LIMIT` and `LLM_DAILY_GLOBAL_LIMIT` in Render. Failed attempts also count. These are request limits, not spending guarantees; configure provider spending alerts and hard limits if available. There is no password reset or email verification yet; store credentials safely.
4. Upload a non-sensitive test TXT or text-based PDF. Ask a question whose answer appears in it, expand the source passage, then sign out and back in to verify the history persists.
5. If a real provider key is configured, the app should show **AI answers enabled** and generate a response. Verify it against the source. The key being configured does not guarantee successful generation; model access, quotas, billing or provider availability can still cause an error.

## Troubleshooting

- **Backend unavailable:** verify `BACKEND_URL` is the Render origin and redeploy Vercel after adding it; check Render service logs and `/api/status`.
- **Security check failed:** verify the browser's exact HTTPS origin is in Render's `CSRF_TRUSTED_ORIGINS`, then restart Render and reload the app. Test the production URL rather than a preview URL unless that preview origin is also trusted.
- **AI answers fail:** check the backend's key, model, provider account and billing. Never share the key in support chats or screenshots. The app returns a generic failure rather than exposing credentials.
- **No text found:** use a text-based PDF rather than an image-only scan, or use a UTF-8 TXT file. OCR is not included.
- **Data disappears locally:** local SQLite is a development database. On Render confirm `DATABASE_URL` points to the managed PostgreSQL database; backups and restore policies still need setup.

## Before sharing publicly
Perform an independent security review, use HTTPS, add registration abuse controls, configure backups and monitoring, review file-upload and prompt-injection risks, implement account recovery and appropriate privacy policies, and set spending controls with your model provider. User isolation and CSRF protections are included but are not a security guarantee.
