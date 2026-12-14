# ASTRA

Personal recon toolkit with web UI. Modules auto-load from `modules/`.

## Setup
    pip install -r requirements.txt
    cp config.example.json config.json
    python run.py

Open http://localhost:8000

## Naya module
`modules/<category>/<name>.py` banao, andar `META` dict aur `run(target, opts, emit)` rakho.
Server restart karo — UI mein apne aap aa jayega.
