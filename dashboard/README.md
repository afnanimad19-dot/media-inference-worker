# Local test dashboard

A tiny local web UI to test the Higgsfield media API by hand: pick a model,
type a prompt, generate an image or video, then view / zoom / pan / download it.

The API key is read from `.env` (repo root or this folder) **server-side** and
is never exposed to the browser.

## Run

```bash
pip install -r requirements.txt      # installs requests + flask
python dashboard/app.py
```

Then open **http://127.0.0.1:5000** in your browser.

- The chip in the top-right shows whether a key was loaded.
- Choose a model (image or video), enter a prompt, hit **Generate**.
- The **Activity** panel shows the live job status while it polls.
- When done: **zoom** with the +/− buttons or mouse wheel, **pan** by dragging,
  **Fit**/**Reset**/double-click to recenter, **Fullscreen**, and **Download**.

## Note on the key

If generation fails with `Invalid credentials`, the key in `.env` has been
rotated/revoked — put a valid `HF_API_KEY_ID` / `HF_API_KEY_SECRET` in `.env`
and restart. Set `PORT=8000 python dashboard/app.py` to use a different port.
