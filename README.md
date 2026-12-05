# Yogur V0.2: Render deployment package

**Independent, experimental search engine. No third-party search APIs.**

## Important
- This archive is prepared for Render but is **not deployed yet**.
- The bundled search index starts empty. **A public site would have no searchable pages until you build and ship an index**. The crawler runs separately and must be run against permitted websites. Re-deploy to ship updated index or arrange persistent storage.
- Render free-tier disks are ephemeral. A local `index.db` written by the server will disappear on restart/redeploy. Don't promise a constantly updating search index on this tier.
- Search queries are not written to application logs. Infrastructure providers and network intermediaries may log metadata. This project is not audited for legal compliance or absolute anonymity.
- The basic in-memory rate limit is experimental and not a substitute for an edge firewall, abuse protection, a security audit, and privacy/legal review.

## Publish from a phone
1. Create an empty GitHub repository (e.g. `yogur-search`) via github.com/new. Choose a repository name that is available.
2. Upload **all files inside this folder** to the repository root, including `render.yaml` and source files. This can be done from GitHub's browser interface in desktop-site mode if necessary.
3. In Render, choose **New > Blueprint** (for the render.yaml configuration), select the repository and review the **Free** instance type. Alternatively choose **New > Web Service**, connect the repo, runtime Python, build command `python -m compileall -q .`, start command `python server.py`, Free plan.
4. Check deployment logs and /health endpoint on your assigned `onrender.com` URL.
5. **Before inviting users**, index a small allowed set of pages locally, add the generated `index.db` to the repository (only public crawled content, no private data), redeploy, and verify `/api/v1/search` results. If you lack a laptop, a limited crawl can be done in Termux; do not attempt large crawling on a phone.

## Local test
`python server.py` then open `http://127.0.0.1:8000`. `python crawler.py https://example.org --limit 10` indexes a permitted website into `index.db`.

This code remains a prototype, not production-hardened.
