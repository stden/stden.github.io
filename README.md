# Denis Stepulenok — Engineering Portfolio

Static site served by GitHub Pages at https://stden.github.io/.

- `index.html` — public English résumé and engineering portfolio. All content is plain HTML, without third-party scripts or fonts.
- `portfolio.css` — responsive portfolio design, keyboard focus, reduced-motion and print support.
- `tools.html` — existing browser utilities: JSON formatter, Base64 converter, hash generator. Uses Tailwind and Alpine.js from CDNs; logic lives in `js/` and `styles.css`.
- `assets/images/photo.jpg` — profile photo, EXIF-free.

The CV text is a snapshot of `data/cv.json` in the separate [CV project](https://github.com/stden/CV). The full portfolio and PDF résumés remain available at https://stden.github.io/CV/. When the CV changes, update the root portfolio as well.

## Preview and tests

Run `python -m http.server 8000` and open http://127.0.0.1:8000/.

```sh
python -m pip install pytest playwright
python -m playwright install chromium
python -m pytest tests/test_portfolio.py -v
```

The browser tests load the root page at five viewport widths, check keyboard navigation and disclosures, ensure the photo and stylesheet load without external requests, and verify portfolio, project, contact and tools links. Desktop and mobile screenshots are generated in `artifacts/` and uploaded by the GitHub Actions workflow. The tests do not alter the separate CV project or send any messages.
