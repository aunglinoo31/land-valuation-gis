# GitHub, Zenodo and hosting

## 1. Fill in the project metadata
Edit `config.yaml → project` (member names, student numbers, GitHub URL, hosted URL) and run
`python -m src.sync_meta`. This writes the names into README.md, `.zenodo.json` and `CITATION.cff`. The web app
reads them from `config.yaml`, so every page shows the title, all members and the supervisor.

## 2. GitHub (public repo with every member's contribution)
```bash
git init && git branch -M main
git add . && git commit -m "Initial project structure"
git remote add origin https://github.com/<user>/land-valuation-gis.git
git push -u origin main
```
* Add every member as a collaborator. **Each member commits their own part from their own account**, for example:
  member 1 GEE scripts + features, member 2 listings cleaning + dataset + Moran, member 3 models + SHAP,
  member 4 web app + deployment. The commit history must show everyone's contribution.
* Before every push, check that nothing private is staged: `git status` must not show `data/private/`.
  The `.gitignore` already excludes it.
* Commit the backend data the hosted app needs: `data/layers/` (gee_features.tif, feature_stack.tif, osm/*.gpkg,
  study_area.geojson), `data/processed/`, `data/models/`, `data/outputs/`. Each file must be < 100 MB. Use a smaller
  study area or `grid_res_m` if the stack is too big.

## 3. Hosting (Streamlit Community Cloud)
1. https://share.streamlit.io → *New app* → choose the repo, branch `main`, main file `app/streamlit_app.py`.
2. *Advanced settings* → Python 3.12.
3. Deploy, then copy the public URL into `config.yaml → project.hosted_url`, run `python -m src.sync_meta`, commit
   and push.

Alternatives: Hugging Face Spaces (Streamlit SDK) or Render (`streamlit run app/streamlit_app.py --server.port $PORT
--server.address 0.0.0.0`).
On free hosting, uploads and retrained models last until the app restarts, which is fine for a demonstration. Show
the update workflow in the report with screenshots.

## 4. Zenodo DOI
1. Log in to https://zenodo.org with GitHub → *GitHub* settings → switch the repository **ON**.
2. On GitHub: *Releases → Draft a new release* → tag `v1.0.0` → publish. Zenodo archives it automatically and
   uses `.zenodo.json`, so all members are authors and "Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab" appears
   in the notes and as a contributor.
3. Copy the DOI into `config.yaml → project.zenodo_doi`, run `python -m src.sync_meta` (this updates the README
   badge), commit and push.
4. Check that the Zenodo record lists every member, and fix any missing ones in the Zenodo web form.
