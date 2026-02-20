# Push to GitHub

Your repo is initialized and the initial commit is done. Follow one of the options below.

## Option A: Create repo on GitHub and push (HTTPS)

1. **Create a new repository on GitHub**
   - Go to https://github.com/new
   - Repository name: e.g. `careersng-ai` or `c-ai`
   - Do **not** initialize with README, .gitignore, or license (we already have them)
   - Create repository

2. **Add remote and push**
   ```powershell
   cd "c:\Users\Emmanuel Anthony\OneDrive\Documenti\PythonProjects\c-ai"
   git remote add origin https://github.com/Numba1ne/careersng-ai.git
   git branch -M main
   git push -u origin main
   ```

3. **README** is already set to `Numba1ne/careersng-ai`.

## Option B: Using GitHub CLI (`gh`)

If you have [GitHub CLI](https://cli.github.com/) installed and logged in:

```bash
cd "c:\Users\Emmanuel Anthony\OneDrive\Documenti\PythonProjects\c-ai"
gh repo create careersng-ai --public --source=. --remote=origin --push
```

README already uses `Numba1ne/careersng-ai`.

## After pushing

- Turn on **Issues** in the repo settings if you want contact via issues.
- Add a **description** and **topics** (e.g. `rag`, `careers`, `nigeria`, `streamlit`, `fastapi`) on the repo page.
