# BugLens Team Workspace

This project combines the three supplied BugLens screens into one workspace with top navigation:
- **Investigation**
- **Overview**
- **Tickets**

## Run locally

Requirements: Python 3 (no packages need to be installed).

```bash
python -m http.server 8000
```

Then open http://localhost:8000 in your browser.

> Run the command from this project folder. Internet access is required for the original screens' Tailwind CDN and Google Fonts assets.

## Share with your teammate using Git

One teammate creates a repository (for example on GitHub) and pushes this folder. Everyone else can clone it:

```bash
git clone <YOUR_REPOSITORY_URL>
cd buglens_team_workspace
python -m http.server 8000
```

To get later changes:

```bash
git pull
```

## Important

This is a **front-end UI integration** of the supplied HTML screens. It does not currently include a shared database, API, authentication, or live synchronization of tickets/investigation data. Git shares code changes; if the team needs everyone to see the same live data, connect the UI to a shared backend/database and deploy it to a shared URL.
