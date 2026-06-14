# Student Portfolio — Riya Sharma

A single-file, static personal portfolio website for a recent **BSc Computer Science** graduate.
Light, modern, academic theme — built with plain HTML, CSS, and vanilla JavaScript. No build step, no dependencies.

🌐 **Live:** https://student.omapps.in

> ⚠️ The content (name, links, projects, contact details) is **demo data** for the persona
> "Riya Sharma". Search-and-replace the placeholders to make it your own.

---

## ✨ Features

- **Sticky navigation** with scroll-spy active-link highlighting
- **Hero** with animated greeting, gradient headline, and a portrait placeholder
- **Featured Projects** card grid
- **Research & Deep-Dives** — publication-style cards with source metadata + tags
- **Skills & Expertise** — progress bars that animate into view, plus a "Collaborate" contact card
- **Extra Curricular Activities** — filterable cards (All / Academic / Hackathons / Community / Leadership)
- **Insights & Articles** card grid
- **Contact form** that opens the visitor's email client pre-filled (`mailto:`)
- **CTA banner**, scrolling skills marquee, and a dark footer with GitHub / LinkedIn / YouTube links
- Scroll-reveal animations, fully responsive, and `prefers-reduced-motion` aware

## 🛠 Tech

| | |
|---|---|
| Markup | Semantic HTML5 |
| Styling | Modern CSS (custom properties, grid, `clamp()`, gradients) |
| Behavior | Vanilla JS (`IntersectionObserver` for reveals, bars, scroll-spy; ECA filtering; form → `mailto`) |
| Fonts | Poppins + Plus Jakarta Sans (Google Fonts) |
| Build | **None** — it's one `index.html` |

## 🚀 Run locally

Just open the file:

```bash
open index.html          # macOS
# or serve it
python3 -m http.server 8000   # then visit http://localhost:8000
```

## 🎨 Make it yours

Everything is demo content. Edit `index.html` and replace:

| Placeholder | What it is |
|---|---|
| `Riya Sharma` / `riya.sharma@example.com` | Name & email |
| `github.com/riyasharma`, `linkedin.com/in/riyasharma`, `youtube.com/@riyasharma` | Social links |
| The `RS` monogram in the `.portrait` block | Swap for a real `<img>` photo |
| Project / research / article cards | Your own work |
| Skills + percentages, ECA entries, education | Your details |

## 📦 Deployment

Deployed as a static site to a VPS behind nginx (HTTPS via Let's Encrypt).
Updating content is a single file copy — no rebuild required.

## 📄 License

MIT — free to use as a starting point for your own portfolio.
