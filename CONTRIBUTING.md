# Contributing

Thanks for considering contributing to My Vision Album.

## Ways to contribute

- Report bugs
- Suggest features
- Improve documentation
- Add tests
- Improve OCR and computer vision logic
- Improve UI and local UX
- Add support for new albums or data import flows

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.catalog.bootstrap_seed
pytest
```

Run the app locally with:

```bash
streamlit run app.py
```

## Contribution guidelines

- Keep changes focused and easy to review.
- Prefer simple, modular Python code.
- Add or update tests when behavior changes.
- Keep the local-first workflow working.
- Do not break the existing CSV-based persistence without a migration path.

## Pull requests

Please include:

- what changed
- why it changed
- how you tested it
- screenshots or short recordings for UI changes when possible

## Issues

When opening an issue, try to include:

- the problem you found
- steps to reproduce it
- expected behavior
- actual behavior
- your environment details

## First-time contributors

If you want to help but do not know where to start, open an issue and ask for a good first task.

## Support the project

If you cannot contribute code right now, you can still help a lot by:

- starring the repository
- sharing it with other collectors
- testing the app and reporting feedback
- contributing catalog data or edge cases
