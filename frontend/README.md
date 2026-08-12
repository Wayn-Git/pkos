# PKOS frontend

A calm, precise shell for the PKOS personal-knowledge OS — dark-first, with a
carefully mirrored light theme.

## Stack

- **React 19 + TypeScript + Vite** and **Tailwind CSS 4** (`@theme` tokens)
- **Motion** (`motion/react`) for chrome springs, presence, and layout motion
- **GSAP** (`gsap`, `SplitText`, `@gsap/react`) for text reveals — streaming
  word drift, empty-state greeting, short settled replies
- **lucide-react** icons, **react-markdown** for grounded answers

## Development

   ```bash
   npm install
   npm run dev      # → http://localhost:5173
   npm run build    # → dist/
   npm run lint     # oxlint
   ```

The frontend talks to the FastAPI backend on `:8000` (`/api/*`,
`/health`). When the backend is offline every surface still renders — chat
shows a graceful error, the palette and search fall back to local behavior,
memory falls back to a demo list — so the shell is always demoable.

## Design system

All tokens live in `src/index.css`:

- **Surfaces** — `--color-bg`, `--color-bg-elevated`, `--color-surface{,-2,-3}`
  (cool near-black in dark, warm paper-white in light)
- **Chrome borders** — `--color-chrome{,-strong}` are white-ink overlays in dark
  mode and dark-ink overlays in light, so hairlines stay crisp on both themes
- **Accent** — `--color-accent` (ion) + `--color-accent-2` (violet), used
  sparingly; `--color-user-bubble` keeps user messages visually distinct
- **Type** — `--font-sans` (Inter, SF-Pro metrics), `--font-serif` (Fraunces,
  used only for the wordmark and empty-state greeting), `--font-mono`
  (JetBrains Mono); tracking tokens `--tracking-{micro,body,title,display}`
- **Motion** — `--ease-{quiet,precise,settle,overshoot}` and
  `--dur-{quick,fast,base,slow}`; springs live in `src/lib/motion.ts`
  (`SPRING.ui | panel | structure | press | enterMessage`)
- **Focus** — `--ring` token; `:focus-visible` gets an inset accent ring

Components follow the subtree naming in `components/` (chrome) and `views/`
(pages). Streaming chat lives in `views/ChatView.tsx`, the reveal front in
`components/ChatMessage.tsx` (`StreamBody → RevealText`), and the streaming
SSE client in `lib/api.ts`.

## Review harness

Deterministic states for screenshots / QA are built in as URL flags:

| Flag | Effect |
|------|--------|
| `?pkos-state=thinking\|streaming\|settled` | Preload a chat state |
| `?pkos-view=<view>` | Land in knowledge/search/agents/memory/settings |
| `?pkos-theme=light\|dark` | Force theme, skip localStorage |
| `?pkos-palette=1` | Open the command palette on load |

Accessibility: `prefers-reduced-motion` disables streaming drift, SplitText
reveals, and the aurora; `prefers-reduced-transparency` swaps glass for solid
surfaces; every interactive element has an accessible label and a visible
focus ring.
