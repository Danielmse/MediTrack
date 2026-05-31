# MediTrack Web

Next.js frontend for MediTrack — a catalog over the [API](../api/README.md)'s
Swedish NPL medication register. Next 16 (App Router, Turbopack), React 19,
TypeScript, Tailwind v4, and [shadcn/ui](https://ui.shadcn.com) on
[Base UI](https://base-ui.com).

## Develop

The catalog reads from the API, so start that first (see
[`../api/README.md`](../api/README.md)). Then, from `apps/web/`:

```bash
npm install
npm run dev                        # http://localhost:3000
```

The page is server-rendered: it fetches on the server, so no API calls leave the
browser and search/paging are plain URL state.

## Configuration

The API base URL defaults to `http://localhost:8000/api/v1`. To point elsewhere
(e.g. a different port), set it in `apps/web/.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## Pages

| Path | Description |
| --- | --- |
| `/` | Medication catalog — browse and search by name (`q`) and ATC prefix (`atc`) |

## Checks

```bash
npm run build
npm run lint
```
