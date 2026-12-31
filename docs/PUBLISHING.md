# Publishing: GitHub + Zenodo DOI

This repository is ready to push to GitHub and archive on Zenodo (which mints a
citable DOI). Two paths to Zenodo are given; **Path A (GitHub integration) is
recommended** because every future release is archived automatically.

---

## 1. Put the code on GitHub

### 1a. Create the repository
- On GitHub, click **New repository**.
  - Owner: your personal account or your org.
  - Name: `carbon-aware-autoscaling` (any name is fine).
  - Visibility: **Public** (required for the free Zenodo integration and for a
    public DOI).
  - Do **not** add a README/License/.gitignore on the web form — this repo already
    has them.

### 1b. Push from your machine
From inside the unzipped `carbon-aware-autoscaling/` folder:

```bash
git init
git add .
git commit -m "Initial release: Carbon-Aware Predictive Autoscaling (IEEE SusTech)"
git branch -M main
git remote add origin https://github.com/<your-user-or-org>/carbon-aware-autoscaling.git
git push -u origin main
```

> First time with `git`? Set your identity once:
> `git config --global user.name "Your Name"` and
> `git config --global user.email "you@example.com"`.
> If pushing over HTTPS asks for a password, use a **personal access token**
> (GitHub → Settings → Developer settings → Personal access tokens), not your
> account password.

After pushing, edit `CITATION.cff` and `README.md` to replace
`<your-org-or-user>` with the real repo URL, then commit and push again.

---

## 2. Mint a DOI on Zenodo — Path A (GitHub integration, recommended)

1. Go to **https://zenodo.org** and **Log in with GitHub** (authorize Zenodo).
2. Open **https://zenodo.org/account/settings/github/** (top-right menu →
   *GitHub*).
3. Find `carbon-aware-autoscaling` in the repository list and flip its switch to
   **ON**. (If it is not listed, click **Sync now**; the repo must be public.)
4. Back on GitHub, create a **release**:
   - Repo → **Releases** → **Draft a new release**.
   - **Choose a tag**: type `v1.0.0` and select *Create new tag on publish*.
   - Release title: `v1.0.0 — IEEE SusTech camera-ready`.
   - Describe it briefly, then click **Publish release**.
5. Within a minute, Zenodo detects the release, archives the repository snapshot,
   and mints a DOI. Find it under **https://zenodo.org/account/settings/github/**
   (the repo row shows a DOI badge) or in your Zenodo **Uploads**.
6. Zenodo creates two DOIs: a **version DOI** (this release) and a **concept DOI**
   (always resolves to the latest version). Cite the **concept DOI** in the paper so
   it never goes stale.

### Finish up
- Copy the DOI badge Markdown from the Zenodo repo row into `README.md` (there is a
  commented-out placeholder near the top) and into `CITATION.cff` (`doi:` field),
  commit, and push.
- Optional but nice: in the Zenodo upload's **Edit** form, confirm the authors,
  ORCIDs, license (MIT), and add the related-identifier link to the paper's IEEE
  Xplore DOI once it is published.

> Zenodo reads `.zenodo.json` (included here) for title, authors, description, and
> license, so the archived record is pre-filled. You can still edit it on Zenodo.

---

## 3. Mint a DOI on Zenodo — Path B (manual upload, no GitHub needed)

Use this if the repo must stay private or you prefer a one-off archive.

1. Zip the project folder (or reuse the delivered `.zip`).
2. Go to **https://zenodo.org** → **New upload**.
3. Upload the zip. Zenodo will **not** read `.zenodo.json` on manual uploads, so fill
   the form by hand:
   - **Upload type**: Software.
   - **Title / Authors / Description / Keywords**: copy from `.zenodo.json` or
     `CITATION.cff`.
   - **License**: MIT.
4. Click **Publish**. The DOI is minted immediately.
5. Add the DOI badge to `README.md` and `CITATION.cff` (and re-upload if you want the
   badge inside the archived copy).

---

## 4. Link the archive from the paper (optional, for camera-ready)

In `paper/main.tex`, you may add a footnote or a line in the Reproducibility section,
e.g.:

```latex
\footnote{Code and data: \url{https://doi.org/10.5281/zenodo.XXXXXXX}}
```

(The current PDF uses non-linking URLs for PDF/A compliance, so `\url{}` renders as
plain text — which is fine for print.) Recompile and re-export the PDF/A before the
EDAS upload.

---

## Notes

- **Author order** here matches the paper (Krovi, Bandopadhyay, Uppala, Rai). Keep it
  identical to the EDAS registration.
- **Public vs. private:** the free Zenodo-GitHub integration needs a public repo. If
  Citibank policy requires review before public release, use Path B into a Zenodo
  *restricted* record, or clear the public release internally first.
- The MIT license covers the **code**. Do not commit the final IEEE-published PDF if
  the copyright transfer forbids it; the accepted/pre-print version is usually
  permitted — check the IEEE author posting policy.
