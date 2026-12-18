# Andres Garcia — Engineering Portfolio

Personal engineering portfolio for **Andres Garcia**, Electrical Engineering student at the University of Texas at Dallas.

**Live site:** https://andres-garcia-hub.github.io/

The site showcases hardware projects in power electronics, PCB design, robotics and embedded systems. It is a static site built with plain HTML, CSS and JavaScript (no framework, no build step) and is hosted for free on GitHub Pages.

## Projects

| Project | Page | Summary |
|---|---|---|
| Pops Combat Robotics | [`projects/pops-combat-robotics/`](projects/pops-combat-robotics/) | 3 lb beetleweight combat robot: electromechanical integration, electrical packaging, CAD and team leadership. |
| Closed-Loop DC-DC Buck Converter | [`projects/buck-converter/`](projects/buck-converter/) | 12 V → 5 V, 1 A LM2596-ADJ buck converter: schematic, two-layer PCB layout and 3D board in Autodesk Fusion Electronics. |
| Robotic Battery Management & Protection System | [`projects/robot-bms/`](projects/robot-bms/) | 3S battery monitor and protection board for the combat robot: BQ76920 AFE, ATtiny1614 C/C++ firmware, PCB, 3D board and robot fit check in Autodesk Fusion. Design files in `projects/robot-bms/files/`. |

All project images are exported from the actual Autodesk Fusion models. The robot images come from an AI-assisted CAD reconstruction and the buck converter and battery management system are AI-assisted Fusion implementations; each page says so.

## Repository layout

```
.
├── index.html                    Home page (intro, featured projects, skills, about, contact)
├── 404.html                      Not-found page (GitHub Pages serves it automatically)
├── projects/
│   ├── pops-combat-robotics/     One folder per project, each with its own index.html
│   ├── buck-converter/
│   └── robot-bms/                Also holds files/ (firmware, schematic, board, library)
├── templates/
│   └── project-template/         Starting point for new project pages (noindex, not linked)
├── assets/
│   ├── css/style.css             All styles; colors and spacing are tokens at the top
│   ├── js/main.js                Mobile nav, scroll reveal, table-of-contents highlight, image lightbox
│   ├── fonts/                    Self-hosted Inter and IBM Plex Mono (SIL Open Font License)
│   └── img/
│       ├── brand/                Favicon, touch icon, social preview image
│       └── projects/<slug>/      Optimized WebP images per project (full size + "-sm" thumbnail)
├── favicon.ico
├── robots.txt
├── sitemap.xml
└── .nojekyll                     Tells GitHub Pages to serve files as-is
```

## Preview locally

Any static file server works. With Python installed:

```bash
cd Andres-Garcia-Hub.github.io
python3 -m http.server 8000
# open http://localhost:8000
```

## Adding a new project

1. Copy `templates/project-template/` to `projects/<project-slug>/` (lowercase, hyphens).
2. Put images in `assets/img/projects/<project-slug>/`. Export WebP at ~1600 px wide plus an ~800 px `-sm` version for thumbnails. Use a transparent or light background for CAD renders.
3. Replace every ALL-CAPS placeholder in the new `index.html` and delete the `<meta name="robots" content="noindex">` line.
4. Only describe work you can back up with real files, photos or data. In results tables, label each value as **Target**, **Calculated** or **Measured**.
5. On the home page, copy one `<a class="project-card">` block in the Projects section and point it at the new page. If the project was listed under "Write-ups in progress", remove it from that list.
6. Add the page's URL to `sitemap.xml`.
7. Preview locally, then commit and push. GitHub Pages redeploys automatically within a minute or two.

Projects listed under "Write-ups in progress" on the home page (wafer yield analysis, battery management system, FPGA motor control) intentionally have no pages yet.

## Deploying to GitHub Pages

This repository is meant to be named **`Andres-Garcia-Hub.github.io`** so it is served at the root URL `https://andres-garcia-hub.github.io/`.

```bash
git remote add origin https://github.com/Andres-Garcia-Hub/Andres-Garcia-Hub.github.io.git
git push -u origin main
```

Then in the repository on GitHub: **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / `/ (root)` → Save.**

All internal links are relative, so the site also works if it is published as a project site under a different repository name (only the canonical URLs, Open Graph URLs and `sitemap.xml` would need updating).

## Privacy

The site intentionally does not publish a phone number, email address, home address or résumé PDF. Contact is through LinkedIn and GitHub. No CAD, weapon or fabrication files for the combat robot are included.

## License

Content, images and project write-ups © 2026 Andres Garcia. All rights reserved.
Fonts: Inter and IBM Plex Mono, used under the SIL Open Font License 1.1.
