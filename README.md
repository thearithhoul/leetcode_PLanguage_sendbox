# Python Sandbox

Write Python 3 on the left and see the output on the right. Made for LeetCode practice.

```bash
npm install
npm run dev
```

Open http://localhost:5173. Press ⌘/Ctrl + Enter to run, or Stop to end an infinite loop.

Python runs inside the browser with [Pyodide](https://pyodide.org), so there is no backend.
The editor underlines mistakes as you type, using [Ruff](https://docs.astral.sh/ruff). Hover to see why.
After each run, a card estimates the time and space Big O from patterns in the code
([public/complexity.py](public/complexity.py)). Check it with `python3 tests/test_complexity.py`.
Pick a theme from the menu above the output. Themes live in [src/themes.css](src/themes.css).
Your code and theme are saved in the browser. `input()` and pip packages are not supported.
