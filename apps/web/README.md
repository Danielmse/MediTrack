# MediTrack Web

Next.js 16 (App Router) frontend for MediTrack. React 19, TypeScript, Tailwind v4,
[shadcn/ui](https://ui.shadcn.com) on [Base UI](https://base-ui.com), Recharts.

All pages are server components — data is fetched on the server and URL search params
drive filter and pagination state. No client-side API calls; the browser never talks
directly to the API.

## Develop

Start the API first (see [`../api/README.md`](../api/README.md)), then:

```bash
cd apps/web
npm install
npm run dev          # → http://localhost:3001
```

```bash
# apps/web/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8001/api/v1
```

## Pages

| Path | Title | Description |
|---|---|---|
| `/home` | Home | Landing page — logo, tagline, feature cards |
| `/` | Medications | Catalog with semantic search and filters (form, route, substance, docs, packages) |
| `/wards` | Wards | Care unit list; region and type filters; expandable rows with stock summary |
| `/wards/[id]` | *Ward name* | Stock tab (on-hand vs par) and orders tab with full history |
| `/orders` | Orders | Order list; status and supplier filters; expandable rows with order stats |
| `/orders/[id]` | *Reference no* | Full order detail with lifecycle timeline and line items |
| `/overview/orders` | Analytics · Orders | Monthly volume area chart; KPI cards (total, on-time rate, avg/month) |
| `/overview/wards` | Analytics · Wards | Orders by ward type bar; orders by region top-5; KPI cards |
| `/info/scope` | Info · Scope | Regulatory posture — MDR, AI Act, data & privacy, project status |
| `/info/dev` | Info · Development | Features, technology stack, and roadmap |

`/overview` redirects to `/overview/orders`. `/info` redirects to `/info/scope`.

## Key components

```
src/components/
  app-sidebar.tsx          Navigation sidebar (shadcn Sidebar)
  site-header.tsx          Dynamic page title from usePathname()
  catalog-filters.tsx      Search form + form/route selects + filters popover
  filters-popover.tsx      Checkbox popover for status, substance, docs, packages
  results-table.tsx        Medications table with expandable detail rows
  wards-table.tsx          Wards table with expandable stock/order preview
  orders-table.tsx         Orders table with expandable stats row
  analytics-charts.tsx     Recharts chart components (area, bar, line) via shadcn ChartContainer
  analytics-tabs.tsx       Orders / Wards tab switcher for /overview
  info-tabs.tsx            Scope / Development tab switcher for /info
  ui/card.tsx              shadcn Card (installed via `npx shadcn add chart`)
  ui/chart.tsx             shadcn ChartContainer + ChartTooltip (Recharts wrapper)
```

## Checks

```bash
npx tsc --noEmit
npx eslint src
npm run build
```

## License

© 2026 Daniel Maturana — Source Available, Evaluation and Review Only. See [LICENSE](../../LICENSE).
