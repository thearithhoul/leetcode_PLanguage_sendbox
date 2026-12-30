# Python Sandbox

Write Python 3 on the left and see the output on the right. Made for LeetCode practice.

**Try it live: https://leetcode-p-language-sendbox.vercel.app/**

## Features

- **Runs in your browser:** Python runs with [Pyodide](https://pyodide.org), so there is nothing to install and no backend.
- **Finds mistakes as you type:** errors are underlined using [Ruff](https://docs.astral.sh/ruff). Hover to see why.
- **Suggests names:** Python keywords, built-ins and your own names appear as you type.
- **Estimates Big O:** each successful run shows the estimated time and space, with the reason. It can be wrong on unusual code.
- **Stops infinite loops:** press Stop and the page keeps working.
- **Seven themes:** One Dark, Terminal, Console, Dark, Cyber, Fall and Light.
- **Remembers your work:** your code and theme are saved in your browser.

Press ⌘/Ctrl + Enter to run. `input()` and pip packages are not supported.

## Run it locally

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

To test the Big O estimator:

```bash
python3 tests/test_complexity.py
```

## Deployment

Every push to `main` is tested and deployed to Vercel by [GitHub Actions](.github/workflows/deploy.yml).
