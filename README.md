# RestTO

**Find a place to rest in Toronto.**

[Live Demo](https://restto-tau.vercel.app/) | [GitHub Repository](https://github.com/akhanali/restTO)

RestTO helps Toronto residents discover nearby public benches
through an interactive map built with real municipal open data.

The project aims to make urban walking more comfortable and
accessible by helping people locate places to rest.


### Features
- Interactive map of 2,042 recorded existing public benches
- Find the five nearest benches to any selected location
- Use your current location to discover nearby seating
- View bench locations and open walking directions in Google Maps

### Tech Stack
React, TypeScript, Vite, Leaflet, Python, GeoJSON

### Data
Bench locations are sourced from the City of Toronto Open Data portal. Availability and accessibility are not independently verified.

### What's Next
RestTO is being developed into a rest-friendly walking navigation tool. The planned routing system will prioritize routes with regularly spaced opportunities to sit, rather than simply choosing the shortest path.

### Run Locally
```bash
npm install
npm run dev
```

**Status:** v0.1 — Bench Finder MVP
